from typing import Annotated

from pydantic import BaseModel, Field, field_validator


TagKey = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,47}$")]


class WorkTag(BaseModel):
    key: str
    category: str
    name_en: str
    name_ar: str


class WorkTagSelection(BaseModel):
    tag_keys: list[TagKey] | None = Field(default=None, max_length=5)

    @field_validator("tag_keys")
    @classmethod
    def reject_duplicate_tags(cls, keys: list[str] | None) -> list[str] | None:
        if keys is not None and len(keys) != len(set(keys)):
            raise ValueError("Artwork tags must be unique.")
        return keys


class UnknownWorkTagError(Exception):
    pass
