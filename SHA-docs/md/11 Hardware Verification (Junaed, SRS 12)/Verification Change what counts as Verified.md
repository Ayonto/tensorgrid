# Change what counts as "Verified"

[Index](../00%20INDEX.md) · Hardware Verification (Junaed, SRS 12) · Backend

Verification compares the host's form with the worker's report, field by field. This example accepts 10% memory difference and no longer checks Python versions.

## backend/verification.py

### 1. Allow more memory difference (0.5 GiB or 10%)

**Find** · [open line 35](../../../backend/verification.py#L35)

```python
        return math.isclose(advertised, actual, abs_tol=.5, rel_tol=.02)
```

**Replace it with**

```python
        return math.isclose(advertised, actual, abs_tol=.5, rel_tol=.10)
```

### 2. Always accept the Python versions

**Find** · [open line 40](../../../backend/verification.py#L40)

```python
        return bool(advertised) and set(advertised).issubset(actual)
```

**Replace it with**

```python
        return True
```

## Check it

The result only changes after a new report from a real worker. Without one, show it with a small automatic test: [Test the API (Swagger, Postman) and run the tests](../3%20Learn/Test%20the%20API%20Swagger%20Postman%20and%20run%20the%20tests.md).

## How to explain it

A GPU model must match exactly after cleaning the text (`_model` removes "NVIDIA", "GeForce", spaces and ™). Memory has a tolerance because drivers reserve some of it. Disk only needs to be at least what was promised.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_node_verification.py`.

---

Search words: hardware verification rule; tolerance; ignore python version; mismatch; change matching; verification logic

<!-- made by _build/build.py, edits here are lost -->
