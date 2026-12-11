**Problem:** The function signature declares a dependency on the entire object, but the actual dependency is only on specific fields. Callers must construct or supply the full object even for narrow operations. Tests must populate all fields even though most are unused.

**Solution:** Replace the object parameter with the specific fields the function actually needs. The function signature then accurately describes its true dependencies.

## Python

```python
from dataclasses import dataclass

# BEFORE: entire UserProfile required, but only email is used
@dataclass
class UserProfile:
    user_id: str
    email: str
    display_name: str
    avatar_url: str
    preferences: dict

def build_welcome_message_t13_before(profile: UserProfile) -> str:
    return f"To: {profile.email}\nWelcome!"  # only email used — VIOLATION

# BEFORE (dict variant): entire dict required, but only "email" key is used
def build_welcome_message_dict_before(user: dict) -> str:
    return f"To: {user['email']}\nWelcome!"  # only "email" key used — VIOLATION


sample_profile = UserProfile(
    user_id="u1",
    email="ann@example.com",
    display_name="Ann",
    avatar_url="https://example.com/a.png",
    preferences={},
)
assert build_welcome_message_t13_before(sample_profile) == "To: ann@example.com\nWelcome!"
assert build_welcome_message_dict_before({'email': 'ann@example.com'}) == "To: ann@example.com\nWelcome!"
```

```python
# AFTER: pass only the field that is actually needed
def build_welcome_message(email: str) -> str:
    return f"To: {email}\nWelcome!"


assert build_welcome_message("ann@example.com") == "To: ann@example.com\nWelcome!"
```

## TypeScript

```typescript
// BEFORE: entire UserProfile required, but only email is used
interface UserProfile {
    userId: string;
    email: string;
    displayName: string;
    avatarUrl: string;
    preferences: Record<string, unknown>;
}

function buildWelcomeMessageT13Before(profile: UserProfile): string {
    return `To: ${profile.email}\nWelcome!`;  // only email used — VIOLATION
}
```

```typescript
// AFTER: pass only the field that is actually needed
function buildWelcomeMessage(email: string): string {
    return `To: ${email}\nWelcome!`;
}
```
