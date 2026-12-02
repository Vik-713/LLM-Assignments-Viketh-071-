# AI Engineering & RAG Systems Course Handbook (2026)

## 1. Grading & Assessment Policy
- **Assignments & Labs**: 40% of final grade (weekly coding labs on RAG, Pydantic AI, LangChain, and LangGraph).
- **Midterm Project**: 30% of final grade (hybrid RAG system with vector store indexing and evaluation).
- **Capstone Project**: 30% of final grade (production multi-tool agent with Web UI and structured outputs).

## 2. Attendance & Late Submission Policy
- **Minimum Attendance**: Students must maintain at least **80% attendance** across lectures and lab sessions to be eligible for the final capstone defense.
- **Late Submissions**: Late lab submissions incur a **10% penalty per 24-hour period** up to a maximum of 3 days (72 hours). Submissions more than 3 days late receive 0 credit unless a documented medical or academic extension is approved in advance.

## 3. Technical Architecture Standards
- **Structured Outputs**: All RAG agents must validate LLM outputs using **Pydantic v2 BaseModel** schemas (`Finding`, `ResearchReport`) with field validators for confidence normalization and source deduplication.
- **Vector Databases**: Local documents (PDFs, Markdown, text) are chunked into 500-character segments with 50-character overlap and indexed in **Chroma DB** and **Qdrant** using `all-MiniLM-L6-v2` embeddings.
- **Context Compaction**: Tool outputs must be compacted within a strict character budget (`max_context_chars=1200`) to prevent context bloat and reduce token latency.

