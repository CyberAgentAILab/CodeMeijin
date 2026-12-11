**Problem:** The semantic meaning of the value is hidden — `status == 'active'` tells you the comparison but not what other statuses exist or what 'active' implies. String literals are vulnerable to silent typos. When a value changes, every occurrence must be found and updated manually.

**Solution:** Extract the value into a named constant at module level, or into an Enum when it is one of a fixed set of choices (providing typo safety and exhaustiveness checking). This applies to every literal kind: a number, a string, bytes, a regular expression or a collection. Name the constant after what the value *represents*, not what it *is*.

## Python

```python
# BEFORE: what other statuses exist besides 'active'? What is 86400?
import time

def calculate_expiration_t11_before(user):
    if user['status'] == 'active':
        return time.time() + 86400


now = time.time()
expiration = calculate_expiration_t11_before({'status': 'active'})
# -1s tolerance: time.time() can step back (NTP)
assert expiration >= now + 86400 - 1
assert calculate_expiration_t11_before({'status': 'suspended'}) is None
```

```python
# AFTER: Enum for the status (typo-safe); constant for the duration
import time
from enum import Enum


class UserStatus(Enum):
    ACTIVE = 'active'
    SUSPENDED = 'suspended'


SECONDS_PER_DAY = 86_400


def calculate_expiration_t11_after(user):
    if user['status'] == UserStatus.ACTIVE.value:
        return time.time() + SECONDS_PER_DAY


now = time.time()
expiration = calculate_expiration_t11_after({'status': 'active'})
# -1s tolerance: time.time() can step back (NTP)
assert expiration >= now + SECONDS_PER_DAY - 1
assert calculate_expiration_t11_after({'status': 'suspended'}) is None
```

The same fixes apply to every other literal kind. Each literal below copies a decision made elsewhere: the PNG file format chose the signature, Japan's postal system chose the postal code format, and the project chose the score weights and the status codes. A value that is one of a fixed set of choices becomes an Enum, even when it is a number:

```python
# BEFORE: what bytes? What pattern? Why these weights? What is 4?
import re


def is_png_t11_before(header):
    return header.startswith(b'\x89PNG\r\n\x1a\n')


def is_postal_code_t11_before(text):
    return re.fullmatch(r'[0-9]{3}-[0-9]{4}', text) is not None


def weighted_score_t11_before(scores):
    pairs = zip(scores, (0.2, 0.3, 0.5))
    return sum(score * weight for score, weight in pairs)


def is_suspended_t11_before(status_code):
    return status_code == 4


assert is_png_t11_before(b'\x89PNG\r\n\x1a\n\x00')
assert not is_png_t11_before(b'\x89PNG\r\n')
assert is_postal_code_t11_before('150-0002')
assert not is_postal_code_t11_before('１５０-０００２')
assert weighted_score_t11_before((10, 10, 10)) == 10
assert is_suspended_t11_before(4)
```

```python
# AFTER: named constants for values; IntEnum for a fixed set of codes
import re
from enum import IntEnum

PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
POSTAL_CODE_PATTERN = re.compile(r'[0-9]{3}-[0-9]{4}')
SCORE_WEIGHTS = (0.2, 0.3, 0.5)


class AccountStatus(IntEnum):
    ACTIVE = 1
    SUSPENDED = 4


def is_png_t11_after(header):
    return header.startswith(PNG_SIGNATURE)


def is_postal_code_t11_after(text):
    return POSTAL_CODE_PATTERN.fullmatch(text) is not None


def weighted_score_t11_after(scores):
    pairs = zip(scores, SCORE_WEIGHTS)
    return sum(score * weight for score, weight in pairs)


def is_suspended_t11_after(status_code):
    return status_code == AccountStatus.SUSPENDED


assert is_png_t11_after(b'\x89PNG\r\n\x1a\n\x00')
assert not is_png_t11_after(b'\x89PNG\r\n')
assert is_postal_code_t11_after('150-0002')
assert not is_postal_code_t11_after('１５０-０００２')
assert weighted_score_t11_after((10, 10, 10)) == 10
assert is_suspended_t11_after(4)
```

## TypeScript

```typescript
// BEFORE: what is 'vip'? What does 10000 represent? What does 0.15 mean?
function getDiscountT11Before(userType: string, cartTotal: number): number {
    if (userType === 'vip' && cartTotal > 10000) {
        return 0.15;
    }
    return 0;
}
```

```typescript
// AFTER: enum for string values; named constants for numeric thresholds
enum UserType {
    VIP = 'vip',
    STANDARD = 'standard',
}

const HIGH_VALUE_CART_THRESHOLD = 10_000;
const VIP_DISCOUNT_RATE = 0.15;

function getDiscountT11After(userType: string, cartTotal: number): number {
    if (userType === UserType.VIP && cartTotal > HIGH_VALUE_CART_THRESHOLD) {
        return VIP_DISCOUNT_RATE;
    }
    return 0;
}
```
