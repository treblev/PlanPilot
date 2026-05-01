# PlanPilot - Core Skills Focus

## 1. Agentic AI Systems
### Screenshot ingestion architecture

PlanPilot uses screenshot parsing as the primary way to collect planning context for the agent.

Flow:

1. User provides screenshots from actual workouts for first step, then later more advanced features (calendars, task lists, workout plans, actual workouts, notes, or planning apps.)
2. Vision/OCR extracts candidate structured records.
3. Candidate records are stored in DuckDB with source tracking, confidence, and review status.
4. The system validates records for missing fields, conflicts, duplicates, impossible dates, and low-confidence extraction.
5. The user reviews and approves candidate records.
6. Approved records become trusted planning data.
7. The agent uses trusted planning data to plan schedules, replan when things change, select the next best task, and explain decisions.

Rule:

Screenshot parsing is ingestion, not the decision layer. The agent must not treat extracted screenshot data as true until it has passed validation and user approval.


## 2. RAG + Memory
The system should use context:
- User preferences (e.g., deep work in afternoons)
- Past behavior (missed tasks, patterns)
- Historical plans
- Combine structured + unstructured data

## 3. Production Thinking
The system must be reliable:
- No schedule conflicts
- Realistic workload
- Explain decisions
- Require user approval before applying plans
- Handle bad or incomplete inputs