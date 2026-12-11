<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-M6: What/How Comment

**Severity:** MEDIUM — Fix when touching the file.

**Trigger:** An inline comment restates what the adjacent code does or how it works instead of why the decision was made.

**How to fix:** Rewrite the comment to state the reasoning the code cannot show, such as a constraint, a tradeoff or a rejected alternative, or delete it when the code already says enough. See [T15: Comment Content Clarification](../transformations/T15.md).

Apply the deletion test first: would removing this comment force a reader to reverse-engineer a non-obvious decision? If no, delete it. If yes, rewrite it to explain the reasoning, not the mechanics.

Categories of reasoning that *do* belong in comments:

- Business constraints or legal requirements ("marketing requirement from 2025-Q1")
- Technical tradeoffs ("deliberately O(n²) here; input is always ≤10 items and the simpler code outweighs the cost")
- Workarounds for external bugs ("library X 2.3 returns null on empty input; guard added until upstream fix is released")
- Rejected alternatives ("tried approach Y in PR #42; failed because Z")

The comment could be generated mechanically from reading the code without knowing *why* the code exists.

Detection patterns — any of these signals a violation:

- Comment describes what a variable is assigned to (`# multiply score by 1.5`)
- Comment describes what a conditional checks (`# check if user is active`)
- Comment describes what a loop iterates over (`# iterate over all records`)
- Comment describes what a function call does (`# save to database`)

```python
# VIOLATION: every comment repeats what the code already says
def process_user_data(user):
    # check if user is active
    if not user.is_active:
        return None

    # multiply score by 1.5 to calculate bonus
    bonus_score = user.score * 1.5

    # cap at 100
    if bonus_score > 100:
        bonus_score = 100

    return bonus_score


from types import SimpleNamespace

assert process_user_data(SimpleNamespace(is_active=True, score=40)) == 60.0
assert process_user_data(SimpleNamespace(is_active=True, score=80)) == 100
assert process_user_data(SimpleNamespace(is_active=False, score=80)) is None
```

```typescript
// VIOLATION: same problem in TypeScript
interface User { isActive: boolean; score: number; }

function processUserData(user: User): number | null {
    // check if user is active
    if (!user.isActive) {
        return null;
    }

    // multiply score by 1.5 to calculate bonus
    const bonusScore = user.score * 1.5;

    // return minimum of bonusScore and 100
    return Math.min(bonusScore, 100);
}
```

**Why it's harmful:** What/How comments create a double-maintenance burden — the comment and the code must be kept in sync. When the code changes and the comment is not updated (the common case), the comment becomes actively misleading. They also add noise that buries genuine Why comments: readers learn to skim all comments, defeating the purpose of writing any.

```python
# FIXED: one comment explains why the 50% bonus and 100 cap exist; no others needed
def calculate_loyalty_bonus(user):
    if not user.is_active:
        return None

    # 2025-Q1 marketing requirement: all retained users receive a 50% score bonus,
    # capped at 100 per the scoring system's maximum value spec
    return min(user.score * 1.5, 100)


from types import SimpleNamespace

assert calculate_loyalty_bonus(SimpleNamespace(is_active=True, score=40)) == 60.0
assert calculate_loyalty_bonus(SimpleNamespace(is_active=True, score=80)) == 100
assert calculate_loyalty_bonus(SimpleNamespace(is_active=False, score=80)) is None
```

```typescript
// FIXED
interface User { isActive: boolean; score: number; }

function calculateLoyaltyBonus(user: User): number | null {
    if (!user.isActive) {
        return null;
    }

    // 2025-Q1 marketing requirement: all retained users receive a 50% score bonus,
    // capped at 100 per the scoring system's maximum value spec
    return Math.min(user.score * 1.5, 100);
}
```

**Guideline:** [Principle](../principles/code_structure.md#inline-comments) — examples: [Python](../python/coding/code_structure.md#inline-comments) | [TypeScript](../typescript/coding/code_structure.md#inline-comments)
