**Problem:** "Arrow code" — each level of nesting adds indentation and a new mental context to track. Error paths are buried at the bottom of long else chains.

**Solution:** Use early returns (guard clauses) to handle each error case at the top of the function. Extract the guard logic into a dedicated validation function. The success path becomes the last line.

**Guideline:** [Python Function Design](../python/coding/function_design.md#use-early-returns-to-reduce-nesting)

## Python

```python
# BEFORE: 5 levels of nesting, success path buried at the center
def submit_order_t3_before(order, user, inventory):
    if order is not None:
        if user is not None:
            if user.get('is_verified'):
                if order.get('item_id') in inventory:
                    if inventory[order['item_id']] >= order.get('quantity', 0):
                        return 'Order submitted'
                    else:
                        return 'Error: Insufficient stock'
                else:
                    return 'Error: Item not found'
            else:
                return 'Error: User not verified'
        else:
            return 'Error: No user'
    else:
        return 'Error: No order'


verified_user = {'is_verified': True}
stock = {'widget': 5}
assert submit_order_t3_before({'item_id': 'widget', 'quantity': 3}, verified_user, stock) == 'Order submitted'
assert submit_order_t3_before({'item_id': 'widget', 'quantity': 9}, verified_user, stock) == 'Error: Insufficient stock'
assert submit_order_t3_before(None, verified_user, stock) == 'Error: No order'
assert submit_order_t3_before({'item_id': 'widget', 'quantity': 1}, {'is_verified': False}, stock) == 'Error: User not verified'
```

```python
# AFTER: flat structure; each guard clause returns immediately
def validate_order_inputs(order, user, inventory):
    if order is None:
        return 'Error: No order'
    if user is None:
        return 'Error: No user'
    if not user.get('is_verified'):
        return 'Error: User not verified'
    if order.get('item_id') not in inventory:
        return 'Error: Item not found'
    if inventory[order['item_id']] < order.get('quantity', 0):
        return 'Error: Insufficient stock'
    return None


def submit_order_t3_after(order, user, inventory):
    error = validate_order_inputs(order, user, inventory)
    if error:
        return error
    return 'Order submitted'


verified_user = {'is_verified': True}
stock = {'widget': 5}
assert submit_order_t3_after({'item_id': 'widget', 'quantity': 3}, verified_user, stock) == 'Order submitted'
assert submit_order_t3_after({'item_id': 'widget', 'quantity': 9}, verified_user, stock) == 'Error: Insufficient stock'
assert submit_order_t3_after(None, verified_user, stock) == 'Error: No order'
assert submit_order_t3_after({'item_id': 'widget', 'quantity': 1}, {'is_verified': False}, stock) == 'Error: User not verified'
```

## TypeScript

```typescript
interface Order {
    item_id: string;
    quantity: number;
}

interface UserAccount {
    is_verified: boolean;
}

type Inventory = Record<string, number>;

// BEFORE: success path at indentation level 5
function submitOrderT3Before(
    order: Order | null,
    user: UserAccount | null,
    inventory: Inventory
): string {
    if (order !== null) {
        if (user !== null) {
            if (user.is_verified) {
                if (order.item_id in inventory) {
                    if (inventory[order.item_id] >= order.quantity) {
                        return 'Order submitted';
                    } else {
                        return 'Error: Insufficient stock';
                    }
                } else {
                    return 'Error: Item not found';
                }
            } else {
                return 'Error: User not verified';
            }
        } else {
            return 'Error: No user';
        }
    } else {
        return 'Error: No order';
    }
}
```

```typescript
interface Order {
    item_id: string;
    quantity: number;
}

interface UserAccount {
    is_verified: boolean;
}

type Inventory = Record<string, number>;

// AFTER: all guards in a flat validation function; success path is the last line
function validateOrderInputs(
    order: Order | null,
    user: UserAccount | null,
    inventory: Inventory
): string | null {
    if (order === null) return 'Error: No order';
    if (user === null) return 'Error: No user';
    if (!user.is_verified) return 'Error: User not verified';
    if (!(order.item_id in inventory)) return 'Error: Item not found';
    if (inventory[order.item_id] < order.quantity) return 'Error: Insufficient stock';
    return null;
}

function submitOrderT3After(
    order: Order | null,
    user: UserAccount | null,
    inventory: Inventory
): string {
    const validationError = validateOrderInputs(order, user, inventory);
    if (validationError) return validationError;
    return 'Order submitted';
}
```
