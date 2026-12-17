from enum import Enum


class Category(str, Enum):
    """Single source of truth for allowed categories.
    Add or rename values here and the API docs, validation and MCP tools all update."""
    food = "food"
    transport = "transport"
    rent = "rent"
    utilities = "utilities"
    shopping = "shopping"
    health = "health"
    entertainment = "entertainment"
    travel = "travel"
    education = "education"
    other = "other"
