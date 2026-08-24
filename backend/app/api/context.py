from contextvars import ContextVar

mutation_source: ContextVar[str] = ContextVar("mutation_source", default="USER")
