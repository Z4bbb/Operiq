# Project overview

## Vision

*From operational signals to intelligent action.* A business operations team should not have to assemble an explanation by hand when performance moves unexpectedly. Operiq detects the movement, investigates it in the available data, and hands over findings that can be checked.

## Purpose

Operiq is an AI-powered Business Operations Intelligence Platform. It is meant to help operations teams monitor performance, detect meaningful deviations, investigate possible explanations, assemble traceable findings, recommend what to verify or investigate next, and eventually automate recurring monitoring and notification.

Most of that is not built yet. See the [roadmap](../planning/roadmap.md) for what exists.

## Intended users

**Working assumption, not validated:** an operations manager at a multi-branch retailer whose systems already record sales and returns, and ideally inventory movements and purchase orders. No such manager has been interviewed.

## Primary use case

> Why did branch X's net sales deviate from expectation last week?

Example of the intended answer: net sales were below the expected range; a named product was unavailable for part of three days (estimated lost sales, labeled as an estimate); supplier evidence shows a late receipt; part of the gap is unexplained; recommended action: verify the stock count.

Today's implementation answers only the first half: whether the week deviated, by how much, and on which days.

## Core capabilities

| Capability | Status |
|---|---|
| Validate operational data against a data contract | In progress |
| Compute net sales and detect weekly deviations statistically | Implemented, on synthetic data only |
| Produce an evidence package and a template report | In progress |
| Investigate causes through inventory and returns evidence | Planned (Milestone 2) |
| Recommend verification and investigation actions | Planned (Milestone 2) |
| Narrate findings with an LLM and validate its claims | Planned (Milestone 3) |
| Investigate with a controlled LangGraph agent | Planned (Milestone 3) |
| Automate monitoring and notifications | Deferred |

## Direction

Portfolio first, product-capable later.

- **Now:** a technically substantial, honest platform that demonstrates data engineering, analytics, AI engineering, agentic workflows, and business problem-solving.
- **Later:** an architecture that can be validated with real businesses and grow into a product. Multi-tenancy, integrations, permissions, and production infrastructure wait until pilot requirements justify them.

> Build for a real operational problem. Demonstrate it with public data. Validate it with businesses before scaling it.

## How it differs from a dashboard or a chatbot

These are design intentions, and their value to users is a hypothesis.

| A dashboard or chatbot typically | Operiq is designed to |
|---|---|
| Show that a number moved | Test the movement against a documented baseline, or say no reliable baseline exists |
| Leave the investigation to the reader | Gather evidence through defined paths |
| Fill gaps with plausible text | State the unexplained remainder and what evidence is missing |
| Treat missing data as nothing happening | Report it as unknown |
| Let a model query data and compute figures | Compute figures deterministically; the model narrates a stored package |
