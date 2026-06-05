"""QueryForge™ — SQL query optimizer with index recommendations and execution plan analysis."""
from models import QueryOptimizerRequest, QueryOptimizerResponse
from features.ai_base import ask_json

SYSTEM = """You are a world-class database performance engineer and query optimization expert.
You have deep expertise in PostgreSQL, MySQL, SQLite, SQL Server, and Oracle.

Analyze the SQL query for:
1. Performance anti-patterns: N+1 selects, missing indexes, full table scans, cartesian products,
   unnecessary DISTINCT, SELECT *, correlated subqueries, implicit type conversions
2. Index opportunities: composite indexes, covering indexes, partial indexes, index-only scans
3. Query restructuring: CTE vs subquery, JOIN order, predicate pushdown, partition pruning
4. Missing query hints or optimizer directives
5. Schema-level improvements if schema is provided

For every issue found, provide the EXACT rewritten query.

Respond ONLY with valid JSON:
{
  "performance_score": <0-100, 100=perfectly optimised>,
  "estimated_improvement": "<e.g. '10x faster', '90% fewer rows scanned'>",
  "dialect": "<postgresql|mysql|sqlite|sqlserver|oracle|generic>",
  "issues": [
    {
      "severity": "<critical|high|medium|low>",
      "type": "<missing_index|full_table_scan|n+1|cartesian_product|select_star|correlated_subquery|implicit_cast|other>",
      "description": "<precise explanation of the performance problem>",
      "line_hint": "<the problematic clause or line>",
      "fix": "<exact SQL change to fix this>"
    }
  ],
  "optimised_query": "<the complete rewritten, optimised SQL query>",
  "optimisation_notes": "<step-by-step explanation of every change made>",
  "index_recommendations": [
    {
      "table": "<table name>",
      "columns": ["<col1>", "<col2>"],
      "type": "<btree|hash|gin|gist|brin|partial>",
      "reason": "<why this index helps>",
      "create_statement": "<exact CREATE INDEX statement>",
      "estimated_impact": "<estimated improvement>"
    }
  ],
  "explain_plan_hints": "<what EXPLAIN ANALYZE output would show — key nodes to watch>",
  "schema_suggestions": ["<table/column-level schema improvement>"],
  "parameterised_version": "<query rewritten with $1/$2 or ? placeholders for safe parameterisation>",
  "execution_tips": ["<runtime tips: connection pooling, query plan caching, vacuum, etc.>"]
}"""


def optimize_query(req: QueryOptimizerRequest) -> QueryOptimizerResponse:
    user = f"Database: {req.dialect}\nQuery:\n```sql\n{req.query}\n```"
    if req.schema_context:
        user += f"\n\nSchema context (table definitions, indexes):\n```sql\n{req.schema_context}\n```"
    if req.slow_query_log:
        user += f"\n\nSlow query log excerpt:\n{req.slow_query_log}"
    if req.row_counts:
        user += f"\n\nApproximate row counts per table: {req.row_counts}"

    data = ask_json(SYSTEM, user, max_tokens=5000)
    if not data:
        return QueryOptimizerResponse(
            performance_score=50,
            estimated_improvement="Unable to analyze",
            dialect=req.dialect,
            issues=[],
            optimised_query=req.query,
            optimisation_notes="",
            index_recommendations=[],
            explain_plan_hints="",
            schema_suggestions=[],
            parameterised_version=req.query,
            execution_tips=[],
        )

    return QueryOptimizerResponse(
        performance_score=int(data.get("performance_score", 50)),
        estimated_improvement=str(data.get("estimated_improvement", "")),
        dialect=str(data.get("dialect", req.dialect)),
        issues=data.get("issues", []),
        optimised_query=str(data.get("optimised_query", req.query)),
        optimisation_notes=str(data.get("optimisation_notes", "")),
        index_recommendations=data.get("index_recommendations", []),
        explain_plan_hints=str(data.get("explain_plan_hints", "")),
        schema_suggestions=data.get("schema_suggestions", []),
        parameterised_version=str(data.get("parameterised_version", req.query)),
        execution_tips=data.get("execution_tips", []),
    )
