"""
orchestrator.py — LangChain LCEL multi-agent pipeline for AgentTrace.

Defines a 4-stage pipeline:
    Discovery → Extraction → Synthesis → Validation

Each stage runs as an independent LangChain chain and returns an AgentResult.
Results are stored in Firestore and passed to the conflict resolver.
"""

from __future__ import annotations

import asyncio
import logging
import os
import uuid
from datetime import datetime
from typing import List, Optional

import yaml
from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from backend.models import AgentResult, AgentType, EventStatus, PipelineState, PipelineStatus
from backend import firestore_client as db

load_dotenv()
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Load agent config from YAML
# ---------------------------------------------------------------------------

def _load_config() -> dict:
    cfg_path = os.path.join(os.path.dirname(__file__), "..", "config", "agents.yaml")
    with open(cfg_path, "r") as f:
        return yaml.safe_load(f)


CFG = _load_config()
AGENT_CFG = CFG.get("agents", {})
TRUSTED_SOURCES: List[str] = CFG.get("conflict_resolution", {}).get("trusted_sources", [])

# ---------------------------------------------------------------------------
# LLM setup (reads OPENAI_API_KEY from env)
# ---------------------------------------------------------------------------

def _get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0.2,
        request_timeout=30,
    )


# ---------------------------------------------------------------------------
# Stage prompt templates
# ---------------------------------------------------------------------------

DISCOVERY_PROMPT = ChatPromptTemplate.from_messages([
    ("system", (
        "You are a Discovery Agent. Your task is to find the most relevant and "
        "authoritative sources for a given research topic. Return a concise summary "
        "of what is known, listing 2–3 key facts with source URLs."
    )),
    ("human", "Research topic: {topic}\nTrusted sources hint: {sources}"),
])

EXTRACTION_PROMPT = ChatPromptTemplate.from_messages([
    ("system", (
        "You are an Extraction Agent. Given raw discovery findings, extract and "
        "structure the key data points. Return a clean, factual summary with "
        "specific numbers, dates, and claims. Cite sources."
    )),
    ("human", "Discovery findings:\n{discovery_content}\n\nTopic: {topic}"),
])

SYNTHESIS_PROMPT = ChatPromptTemplate.from_messages([
    ("system", (
        "You are a Synthesis Agent. Combine the extracted findings into a coherent "
        "narrative. Resolve any minor contradictions by preferring more specific data. "
        "Return a single well-structured paragraph."
    )),
    ("human", "Extracted content:\n{extraction_content}\n\nTopic: {topic}"),
])

VALIDATION_PROMPT = ChatPromptTemplate.from_messages([
    ("system", (
        "You are a Validation Agent. Review the synthesized content for factual "
        "consistency, logical coherence, and accuracy. Flag any uncertain claims. "
        "Return: VALID or UNCERTAIN followed by your reasoning."
    )),
    ("human", "Synthesized content:\n{synthesis_content}\n\nTopic: {topic}"),
])


# ---------------------------------------------------------------------------
# Individual agent runners
# ---------------------------------------------------------------------------

async def _run_agent(
    request_id: str,
    agent_type: AgentType,
    prompt_value: str,
    source_hint: str,
    confidence: float,
) -> AgentResult:
    """Run a single LLM call and wrap the output as an AgentResult."""
    event_id = str(uuid.uuid4())
    try:
        llm = _get_llm()
        # Simple chain: prompt → LLM → string output
        chain = StrOutputParser()
        content = await asyncio.get_event_loop().run_in_executor(
            None, lambda: llm.invoke(prompt_value).content
        )
        result = AgentResult(
            event_id=event_id,
            request_id=request_id,
            agent_type=agent_type,
            source=source_hint,
            timestamp=datetime.utcnow(),
            confidence=confidence,
            content=content,
            status=EventStatus.SUCCESS,
        )
    except Exception as exc:
        logger.error("Agent %s failed: %s", agent_type, exc)
        result = AgentResult(
            event_id=event_id,
            request_id=request_id,
            agent_type=agent_type,
            source=source_hint,
            timestamp=datetime.utcnow(),
            confidence=0.0,
            content=f"[ERROR] {exc}",
            status=EventStatus.ERROR,
        )

    db.store_agent_result(result)
    return result


# ---------------------------------------------------------------------------
# LCEL-style pipeline stages (each returns AgentResult)
# ---------------------------------------------------------------------------

async def run_discovery_stage(
    request_id: str,
    topic: str,
    sources: Optional[List[str]],
) -> AgentResult:
    sources_str = ", ".join(sources) if sources else "general web"
    prompt = DISCOVERY_PROMPT.format_messages(topic=topic, sources=sources_str)
    prompt_str = "\n".join(m.content for m in prompt)
    source_hint = sources[0] if sources else "web-search"
    confidence = AGENT_CFG.get("discovery", {}).get("weight", 1.0)
    return await _run_agent(request_id, AgentType.DISCOVERY, prompt_str, source_hint, confidence)


async def run_extraction_stage(
    request_id: str,
    topic: str,
    discovery_result: AgentResult,
) -> AgentResult:
    prompt = EXTRACTION_PROMPT.format_messages(
        discovery_content=discovery_result.content,
        topic=topic,
    )
    prompt_str = "\n".join(m.content for m in prompt)
    confidence = AGENT_CFG.get("extraction", {}).get("weight", 0.75)
    return await _run_agent(
        request_id, AgentType.EXTRACTION, prompt_str, discovery_result.source, confidence
    )


async def run_synthesis_stage(
    request_id: str,
    topic: str,
    extraction_result: AgentResult,
) -> AgentResult:
    prompt = SYNTHESIS_PROMPT.format_messages(
        extraction_content=extraction_result.content,
        topic=topic,
    )
    prompt_str = "\n".join(m.content for m in prompt)
    confidence = AGENT_CFG.get("synthesis", {}).get("weight", 0.5)
    return await _run_agent(
        request_id, AgentType.SYNTHESIS, prompt_str, extraction_result.source, confidence
    )


async def run_validation_stage(
    request_id: str,
    topic: str,
    synthesis_result: AgentResult,
) -> AgentResult:
    prompt = VALIDATION_PROMPT.format_messages(
        synthesis_content=synthesis_result.content,
        topic=topic,
    )
    prompt_str = "\n".join(m.content for m in prompt)
    confidence = AGENT_CFG.get("validation", {}).get("weight", 0.85)
    return await _run_agent(
        request_id, AgentType.VALIDATION, prompt_str, synthesis_result.source, confidence
    )


# ---------------------------------------------------------------------------
# Full pipeline orchestrator
# ---------------------------------------------------------------------------

async def run_pipeline(state: PipelineState) -> List[AgentResult]:
    """
    Execute the 4-stage pipeline for a given PipelineState.

    Returns all AgentResult objects (one per stage).
    Errors in one stage are recorded but do not block subsequent stages.
    """
    logger.info("Starting pipeline for request_id=%s topic=%r", state.request_id, state.topic)
    db.update_pipeline_status(state.request_id, PipelineStatus.PROCESSING)

    results: List[AgentResult] = []

    try:
        # Stage 1: Discovery
        discovery = await run_discovery_stage(
            state.request_id, state.topic, state.trusted_sources or None
        )
        results.append(discovery)

        # Stage 2: Extraction (uses discovery output)
        extraction = await run_extraction_stage(state.request_id, state.topic, discovery)
        results.append(extraction)

        # Stage 3: Synthesis (uses extraction output)
        synthesis = await run_synthesis_stage(state.request_id, state.topic, extraction)
        results.append(synthesis)

        # Stage 4: Validation (uses synthesis output)
        validation = await run_validation_stage(state.request_id, state.topic, synthesis)
        results.append(validation)

        db.update_pipeline_status(state.request_id, PipelineStatus.COMPLETED)
        logger.info("Pipeline completed for request_id=%s", state.request_id)

    except Exception as exc:
        logger.error("Pipeline failed for request_id=%s: %s", state.request_id, exc)
        db.update_pipeline_status(state.request_id, PipelineStatus.FAILED)

    return results
