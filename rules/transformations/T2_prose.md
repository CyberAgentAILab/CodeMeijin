**Problem:** Nested loops combine iteration, filtering, and record creation into a single dense block. The inner body costs the reader two facts to reach — this outer item, this inner item — and holds two concerns while doing it.

**Solution:** Extract the inner loop body as a named predicate and a named record constructor. Reduce the inner loop to a filtered map on the inner collection. The result costs one fact instead of two.

**Required only at the limit:** [SMELL-H2](../smells/SMELL-H2.md) reports a line only when its count of facts reaches `nesting_limit`, and the count includes every construct around the loop. Apply this transformation when the count inside the loop reaches that limit, or when the two concerns are worth naming.

**Guideline:** [Cognitive Load — Discharge](../principles/cognitive_load.md#discharge-why-extraction-is-always-the-fix)

## Python

```python
# BEFORE: two concerns inside a nested loop (matching + record creation)
def find_matching_pairs_t2_before(items_a, items_b):
    matches = []
    for item_a in items_a:
        for item_b in items_b:
            if (item_a['category'] == item_b['category'] and
                    item_a['score'] + item_b['score'] > 100):
                matches.append({
                    'a': item_a['name'],
                    'b': item_b['name'],
                    'combined': item_a['score'] + item_b['score']
                })
    return matches


group_a = [{'name': 'a1', 'category': 'x', 'score': 60}]
group_b = [
    {'name': 'b1', 'category': 'x', 'score': 50},   # 110 > 100, same category
    {'name': 'b2', 'category': 'x', 'score': 30},   # 90, excluded
    {'name': 'b3', 'category': 'y', 'score': 90},   # different category
]
assert find_matching_pairs_t2_before(group_a, group_b) == [
    {'a': 'a1', 'b': 'b1', 'combined': 110}
]
```

```python
# AFTER: predicate and constructor extracted; outer loop remains
def items_are_compatible(item_a, item_b):
    return (item_a['category'] == item_b['category'] and
            item_a['score'] + item_b['score'] > 100)


def create_pair_record(item_a, item_b):
    return {
        'a': item_a['name'],
        'b': item_b['name'],
        'combined': item_a['score'] + item_b['score']
    }


def find_pairs_for_item(item_a, items_b):
    return [
        create_pair_record(item_a, item_b)
        for item_b in items_b
        if items_are_compatible(item_a, item_b)
    ]


def find_matching_pairs_t2_after(items_a, items_b):
    all_pairs = []
    for item_a in items_a:
        all_pairs.extend(find_pairs_for_item(item_a, items_b))
    return all_pairs


group_a = [{'name': 'a1', 'category': 'x', 'score': 60}]
group_b = [
    {'name': 'b1', 'category': 'x', 'score': 50},   # 110 > 100, same category
    {'name': 'b2', 'category': 'x', 'score': 30},   # 90, excluded
    {'name': 'b3', 'category': 'y', 'score': 90},   # different category
]
assert find_matching_pairs_t2_after(group_a, group_b) == [
    {'a': 'a1', 'b': 'b1', 'combined': 110}
]
```

## TypeScript

```typescript
interface ItemA {
    name: string;
    category: string;
    score: number;
}

interface ItemB {
    name: string;
    category: string;
    score: number;
}

interface MatchedPair {
    a: string;
    b: string;
    combined: number;
}

// BEFORE: matching and record creation collapsed into nested loop
function findMatchingPairsT2Before(itemsA: ItemA[], itemsB: ItemB[]): MatchedPair[] {
    const matches: MatchedPair[] = [];
    for (const itemA of itemsA) {
        for (const itemB of itemsB) {
            if (itemA.category === itemB.category && itemA.score + itemB.score > 100) {
                matches.push({ a: itemA.name, b: itemB.name, combined: itemA.score + itemB.score });
            }
        }
    }
    return matches;
}
```

```typescript
interface ItemA {
    name: string;
    category: string;
    score: number;
}

interface ItemB {
    name: string;
    category: string;
    score: number;
}

interface MatchedPair {
    a: string;
    b: string;
    combined: number;
}

// AFTER: predicate and constructor named; inner loop becomes filter+map
function itemsAreCompatible(itemA: ItemA, itemB: ItemB): boolean {
    return itemA.category === itemB.category && itemA.score + itemB.score > 100;
}

function createPairRecord(itemA: ItemA, itemB: ItemB): MatchedPair {
    return { a: itemA.name, b: itemB.name, combined: itemA.score + itemB.score };
}

function findPairsForItem(itemA: ItemA, itemsB: ItemB[]): MatchedPair[] {
    return itemsB
        .filter(itemB => itemsAreCompatible(itemA, itemB))
        .map(itemB => createPairRecord(itemA, itemB));
}

function findMatchingPairsT2After(itemsA: ItemA[], itemsB: ItemB[]): MatchedPair[] {
    const allPairs: MatchedPair[] = [];
    for (const itemA of itemsA) {
        allPairs.push(...findPairsForItem(itemA, itemsB));
    }
    return allPairs;
}
```
