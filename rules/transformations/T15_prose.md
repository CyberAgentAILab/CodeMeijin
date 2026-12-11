**Problem:** What/How comments create a double-maintenance burden. When the code changes, the comment is often not updated, causing it to silently lie. They also add noise that makes genuine Why comments harder to spot: readers learn to skip all comments.

**Solution:** Apply the deletion test — would removing this comment force a reader to reverse-engineer a non-obvious decision? If no, delete it. If yes, rewrite it to capture the reasoning: business constraints, technical tradeoffs, workarounds, or rejected alternatives.

**Guideline:** [Python](../python/coding/code_structure.md#inline-comments) | [TypeScript](../typescript/coding/code_structure.md#inline-comments)

## Python

```python
# BEFORE: every comment narrates code that already speaks for itself
def process_user_data_t15_before(user):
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

assert process_user_data_t15_before(SimpleNamespace(is_active=True, score=40)) == 60.0
assert process_user_data_t15_before(SimpleNamespace(is_active=True, score=90)) == 100
assert process_user_data_t15_before(SimpleNamespace(is_active=False, score=90)) is None
```

```python
# AFTER: all What/How comments deleted; one Why comment explains the non-obvious rule
def calculate_loyalty_bonus_t15_after(user):
    if not user.is_active:
        return None

    # 2025-Q1 marketing requirement: retained users receive a 50% score bonus,
    # capped at 100 per the scoring system's maximum value spec
    return min(user.score * 1.5, 100)


from types import SimpleNamespace

assert calculate_loyalty_bonus_t15_after(SimpleNamespace(is_active=True, score=40)) == 60.0
assert calculate_loyalty_bonus_t15_after(SimpleNamespace(is_active=True, score=90)) == 100
assert calculate_loyalty_bonus_t15_after(SimpleNamespace(is_active=False, score=90)) is None
```

## TypeScript

```typescript
// BEFORE: comments narrate code that already speaks for itself
interface User { isActive: boolean; score: number; }

function processUserDataT15Before(user: User): number | null {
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

```typescript
// AFTER: all What/How comments deleted; one Why comment explains the non-obvious rule
interface User { isActive: boolean; score: number; }

function calculateLoyaltyBonusT15After(user: User): number | null {
    if (!user.isActive) {
        return null;
    }

    // 2025-Q1 marketing requirement: retained users receive a 50% score bonus,
    // capped at 100 per the scoring system's maximum value spec
    return Math.min(user.score * 1.5, 100);
}
```
