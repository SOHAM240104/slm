# Demo prompts for Research MCP

Use these in Cursor, Claude Desktop, or MCP Inspector after starting the server.

## Discovery

```
Show every interview mentioning password reset.
```

```
List all projects and how many sessions each has.
```

```
What themes exist in the Onboarding project?
```

## Analysis

```
Summarize onboarding pain points with supporting quotes.
```

```
Compare Checkout vs Onboarding complaints.
```

```
Find quotes about failed transactions in the Payments project.
```

## Agentic (use MCP prompts)

```
/research_analyst query="What frustrates users about search?" project_name="Search"
```

```
/pain_points_by_project project_name="Onboarding"
```

```
/cross_project_comparison project_a="Checkout" project_b="Payments" topic="mobile"
```

## Wow features

```
Generate personas for the Onboarding project.
```

```
Find contradictions about checkout in the Checkout project.
```

```
Write a PRD section for password reset based on Payments research.
```

```
Show how customer feedback themes evolved over time in Search.
```

## Expected behavior

- Every analytical response should include `source_refs` with `transcript_id`, `annotation_id`, and timestamps
- `semantic_search` returns ranked chunks with scores
- `get_clip` returns mock video URL + start/end ms for quote playback
