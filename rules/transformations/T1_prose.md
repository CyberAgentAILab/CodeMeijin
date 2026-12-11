**Problem:** Long functions force readers to hold the whole function in memory. Distinct phases — filtering, computing, formatting — become tangled, making individual operations hard to test or reuse.

**Solution:** Identify each distinct operation and extract it into a named helper function. The original function becomes a short orchestrator that shows clear data flow.

**Guideline:** [Python](../python/coding/function_design.md#keep-functions-and-classes-small) | [TypeScript](../typescript/coding/function_design.md#keep-functions-and-classes-small)

## Python

```python
# BEFORE: 20+ lines, three responsibilities mixed together
def generate_report_t1_before(users):
    active_users = []
    for user in users:
        if user['is_active']:
            active_users.append(user)

    total_score = sum(user['score'] for user in active_users)
    average_score = total_score / len(active_users) if active_users else 0.0

    report_lines = []
    for user in active_users:
        if user['score'] >= 90:
            grade = 'A'
        elif user['score'] >= 70:
            grade = 'B'
        else:
            grade = 'C'
        report_lines.append(f"{user['name']}: {grade}")

    report_lines.append(f"Class average: {average_score:.1f}")
    return '\n'.join(report_lines)


sample_users = [
    {'name': 'Ann', 'score': 95, 'is_active': True},
    {'name': 'Bob', 'score': 60, 'is_active': True},
    {'name': 'Cy', 'score': 80, 'is_active': False},
]
assert generate_report_t1_before(sample_users) == "Ann: A\nBob: C\nClass average: 77.5"
```

```python
# AFTER: each function has one clear purpose; orchestrator is 3 lines
def filter_active_users_t1(users):
    return [user for user in users if user['is_active']]


def calculate_average_score(users):
    if not users:
        return 0.0
    return sum(user['score'] for user in users) / len(users)


def grade_from_score(score):
    if score >= 90:
        return 'A'
    if score >= 70:
        return 'B'
    return 'C'


def format_user_line(user):
    return f"{user['name']}: {grade_from_score(user['score'])}"


def format_report(active_users, average_score):
    user_lines = [format_user_line(user) for user in active_users]
    summary_line = f"Class average: {average_score:.1f}"
    return '\n'.join(user_lines + [summary_line])


def generate_report_t1_after(users):
    active_users = filter_active_users_t1(users)
    average_score = calculate_average_score(active_users)
    return format_report(active_users, average_score)


sample_users = [
    {'name': 'Ann', 'score': 95, 'is_active': True},
    {'name': 'Bob', 'score': 60, 'is_active': True},
    {'name': 'Cy', 'score': 80, 'is_active': False},
]
assert generate_report_t1_after(sample_users) == "Ann: A\nBob: C\nClass average: 77.5"
```

## TypeScript

```typescript
interface UserRecord {
    name: string;
    score: number;
    is_active: boolean;
}

// BEFORE: 25+ lines, filtering/computing/formatting mixed together
function generateReportT1Before(users: UserRecord[]): string {
    const activeUsers: UserRecord[] = [];
    for (const user of users) {
        if (user.is_active) {
            activeUsers.push(user);
        }
    }

    const totalScore = activeUsers.reduce((sum, user) => sum + user.score, 0);
    const averageScore = activeUsers.length > 0 ? totalScore / activeUsers.length : 0;

    const reportLines: string[] = [];
    for (const user of activeUsers) {
        let grade: string;
        if (user.score >= 90) {
            grade = 'A';
        } else if (user.score >= 70) {
            grade = 'B';
        } else {
            grade = 'C';
        }
        reportLines.push(`${user.name}: ${grade}`);
    }

    reportLines.push(`Class average: ${averageScore.toFixed(1)}`);
    return reportLines.join('\n');
}
```

```typescript
interface UserRecord {
    name: string;
    score: number;
    is_active: boolean;
}

// AFTER: each function has one clear purpose
function filterActiveUsers(users: UserRecord[]): UserRecord[] {
    return users.filter(user => user.is_active);
}

function calculateAverageScore(users: UserRecord[]): number {
    if (users.length === 0) return 0;
    return users.reduce((sum, user) => sum + user.score, 0) / users.length;
}

function gradeFromScore(score: number): string {
    if (score >= 90) return 'A';
    if (score >= 70) return 'B';
    return 'C';
}

function formatUserLine(user: UserRecord): string {
    return `${user.name}: ${gradeFromScore(user.score)}`;
}

function formatReport(activeUsers: UserRecord[], averageScore: number): string {
    const userLines = activeUsers.map(formatUserLine);
    const summaryLine = `Class average: ${averageScore.toFixed(1)}`;
    return [...userLines, summaryLine].join('\n');
}

function generateReportT1After(users: UserRecord[]): string {
    const activeUsers = filterActiveUsers(users);
    const averageScore = calculateAverageScore(activeUsers);
    return formatReport(activeUsers, averageScore);
}
```
