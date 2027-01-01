# Check input (Pydantic)

[Index](../00%20INDEX.md) · Learn

```python
class ReviewIn(BaseModel):
    stars: int = Field(ge=1, le=5)                                  # required, 1 to 5
    title: str = Field(min_length=3, max_length=100)                # required text
    comment: str | None = Field(default=None, max_length=500)       # optional
    level: Literal["low", "normal", "high"] = "normal"              # only these words
    phone: str = Field(pattern=r"^01[3-9]\d{8}$")                   # Bangladeshi mobile number
    email: str = Field(pattern=r"^\S+@\S+\.\S+$")
    price: Decimal = Field(gt=0, le=100000, decimal_places=2)
    tags: list[str] = Field(default=[], max_length=5)               # at most 5 items
```

Own rule for one field:

```python
    @field_validator("title")
    @classmethod
    def _no_numbers(cls, value):
        if any(c.isdigit() for c in value):
            raise ValueError("The title cannot contain numbers.")
        return value.strip()
```

Rule between two fields (must be inside the class, after the fields):

```python
    @model_validator(mode="after")
    def _dates(self):
        if self.end <= self.start:
            raise ValueError("The end must be after the start.")
        return self
```

The user sees the text automatically: FastAPI answers 422, and `core/api.js` makes it readable. A rule that needs the **database** (for example "name already used") belongs in the endpoint with `HTTPException(409, …)`.

Working examples: [Add a rule between two fields (RAM must be at least VRAM)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20rule%20between%20two%20fields%20RAM%20must%20be%20at%20least%20VRAM.md), [Change a validation limit (minimum hourly rate ৳10)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Change%20a%20validation%20limit%20minimum%20hourly%20rate%20%E0%A7%B310.md), [Do not allow two open jobs with the same name](../7%20F8%20Job%20Submission/F8%20Do%20not%20allow%20two%20open%20jobs%20with%20the%20same%20name.md).

---

Search words: validation pydantic field required min max length regex pattern email phone error message validator

<!-- made by _build/build.py, edits here are lost -->
