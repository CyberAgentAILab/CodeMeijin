# Git Guidelines

This directory contains guidelines for git workflow, commit conventions, and release management.

## Main Documents

📖 **[Git Workflow Guidelines](./workflow.md)** - Complete guide covering:

- **Development hierarchy**: Understanding the four-level workflow (Commits → Issues → Milestones → Releases)
- **Conventional Commits**: Commit message format and conventions
- **Branch workflow**: When and how to create branches
- **Pull requests**: PR creation, review, and merge strategy
- **Milestones**: Project management with time-bound goals and progress tracking
- **Semantic versioning**: Version numbering and release process

🔧 **[Setup Validation & Automation](./setup-validation.md)** - Implementation guide for:

- **Automated commit validation**: Enforce Conventional Commits in CI/CD
- **Automated releases**: Generate releases and changelogs automatically
- **Reusable workflows**: Use centralized GitHub Actions in derivative repos
- **Setup script**: One-command setup generates all workflow and configuration files
- **Local development**: Set up pre-commit hooks

**Key Feature**: Setup script generates workflow files and configuration files from templates, ensuring consistency while keeping configuration explicit and visible in your repository.

## Quick Links

### Workflow Guidelines
- [Commit Message Format](./workflow.md#commit-message-format-conventional-commits)
- [Branch Naming Conventions](./workflow.md#branch-naming-conventions)
- [Pull Request Workflow](./workflow.md#create-pull-request)
- [Squash Merge Strategy](./workflow.md#6-merge-with-squash-strategy)
- [AI Agents and the Project Board](./workflow.md#ai-agents-and-the-project-board)
- [Milestones](./workflow.md#level-3-milestones-grouping-progress-tracking)
- [When to Create Milestones](./workflow.md#when-to-create-milestones)
- [Milestone Workflow](./workflow.md#milestone-workflow)
- [Release Process](./workflow.md#level-4-releases-version-packaging)

### Automation Setup
- [Quick Setup](./setup-validation.md#quick-setup) - Automated setup with script
- [What's Automated](./setup-validation.md#whats-automated) - Config files and automation
- [Local Development Setup](./setup-validation.md#local-development-setup-optional)

## Overview

The git workflow in this project follows a hierarchical structure:

```
📋 Project Planning → 🎯 Milestones → 📝 Issues & PRs → 💻 Commits → 📦 Releases
```

Each level has specific guidelines and purposes:

- **Milestones**: Time-bound goals grouping related issues (releases, sprints, features)
- **Issues & Pull Requests**: Track individual tasks from project decisions
- **Commits**: Fine-grained changes using Conventional Commits
- **Releases**: Version packages using Semantic Versioning
- **Project Board**: A projection of issue/PR state that an AI agent keeps in sync as bookkeeping; humans own the decisions it displays

See [workflow.md](./workflow.md) for the complete guide covering all workflow levels.
