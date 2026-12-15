from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from services.data_cleaning import CleaningOperation


Id = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Column = Annotated[str, Field(min_length=1, max_length=512)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProjectCreate(Contract):
    name: Name


class Pagination(Contract):
    page: int = Field(default=1, ge=1, le=250_000)
    page_size: int = Field(default=25, ge=1, le=100)


class Scope(Contract):
    project_id: Id


class DatasetList(Scope, Pagination):
    pass


class VersionScope(Scope):
    version_id: Id | None = None


class Browse(VersionScope, Pagination):
    search: str = Field(default="", max_length=160)
    filter_column: Column | None = None
    filter_value: str | None = Field(default=None, max_length=160)
    sort_column: Column | None = None
    sort_direction: Literal["asc", "desc"] = "asc"


class Upload(Scope):
    name: Name | None = None
    worksheet: str | None = Field(default=None, max_length=31)
    encoding: Literal["utf-8", "utf-8-sig", "utf-16", "cp1252", "latin-1"] | None = None
    delimiter: Literal[",", ";", "\t", "|"] | None = None
    allow_duplicate: Literal["true", "false"] = "false"


class Activate(Scope):
    version_id: Id


class RoleCorrection(Activate):
    column: Column
    role: str | None = Field(max_length=40)


class Clean(VersionScope):
    mode: Literal["preview", "confirm"]
    operations: list[CleaningOperation] = Field(min_length=1, max_length=20)
    preview_token: str | None = Field(default=None, max_length=2048)
    confirmed: bool = Field(default=False, strict=True)
    activate: bool = Field(default=False, strict=True)
    sample_size: int = Field(default=5, ge=0, le=10, strict=True)
