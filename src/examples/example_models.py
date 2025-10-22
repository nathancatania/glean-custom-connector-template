"""Example Pydantic models for a fictional vendor API.

This demonstrates how to structure your vendor-specific models.
Replace these with models that match your actual vendor's API schema.
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class ExampleUser(BaseModel):
    """Example user model from vendor API."""

    id: int
    email: EmailStr
    name: str
    display_name: str | None = None
    avatar_url: str | None = None
    team_ids: list[int] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "id": 12345,
                "email": "john.doe@company.com",
                "name": "john.doe",
                "display_name": "John Doe",
                "avatar_url": "https://vendor.com/avatars/12345.jpg",
                "team_ids": [1, 5, 12],
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
            }
        }


class ExampleTeam(BaseModel):
    """Example team/group model from vendor API."""

    id: int
    name: str
    display_name: str
    description: str | None = None
    member_ids: list[int] = Field(default_factory=list)
    created_at: datetime

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "id": 5,
                "name": "engineering",
                "display_name": "Engineering Team",
                "description": "Product engineering team",
                "member_ids": [12345, 12346, 12347],
                "created_at": "2023-06-01T00:00:00Z",
            }
        }


class ExampleDocument(BaseModel):
    """Example document model from vendor API.

    This could represent a ticket, conversation, project, page, etc.
    depending on your vendor's domain.
    """

    id: int
    title: str
    body: str
    summary: str | None = None
    status: str = "open"
    priority: str = "normal"
    owner_id: int
    assignee_ids: list[int] = Field(default_factory=list)
    team_id: int | None = None
    tags: list[str] = Field(default_factory=list)
    is_public: bool = False
    url: str
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "id": 9876,
                "title": "Example Support Ticket",
                "body": "Customer is having issues with login...",
                "summary": "Login issues reported by customer",
                "status": "in_progress",
                "priority": "high",
                "owner_id": 12345,
                "assignee_ids": [12345, 12346],
                "team_id": 5,
                "tags": ["login", "authentication", "urgent"],
                "is_public": False,
                "url": "https://vendor.com/tickets/9876",
                "created_at": "2024-01-20T09:00:00Z",
                "updated_at": "2024-01-20T14:30:00Z",
            }
        }
