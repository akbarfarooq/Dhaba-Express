# Spec-Driven Development

Use specification-driven development for all feature work in this project. Treat the approved feature specification as the source of truth for expected behavior.

## Workflow

1. **Understand the request.** Inspect the relevant project files and identify the user goal, affected behavior, constraints, and dependencies. Reuse the project's existing patterns and technology; do not assume an unverified stack or invent product behavior.
2. **Write or update the spec before implementation.** Keep feature specifications in `specs/`. For a small change, a concise spec is enough. If a relevant spec already exists, update it rather than creating a duplicate.
3. **Make the spec testable.** Include:
   - Problem and intended outcome
   - Scope, including important exclusions
   - Functional requirements and user-visible behavior
   - Acceptance criteria phrased as observable outcomes
   - Relevant validation, error, empty, and boundary cases
   - Applicable constraints, dependencies, and unresolved questions
4. **Resolve material ambiguity.** Ask the user when multiple reasonable interpretations would change scope, data, security, or user-visible behavior. Record agreed decisions in the spec. Do not block on details that can be safely derived from the existing code or conventions.
5. **Implement against the spec.** Make the smallest change that satisfies its acceptance criteria. Keep implementation, tests, and directly related documentation consistent with the spec. Do not add behavior outside the agreed scope.
6. **Verify and report.** Run the smallest relevant existing tests, checks, or build. Verify each acceptance criterion, fix regressions caused by the change, and report what changed, what was tested, and any unverified criteria or blockers.

## Working Rules

- Keep specifications concise, version-appropriate, and understandable without relying on chat history.
- Do not silently treat assumptions as requirements. Mark unknowns explicitly and resolve consequential ones before coding.
- Add or update focused tests for new or changed behavior; use acceptance criteria to guide test cases.
- If implementation reveals a necessary change to expected behavior, update the spec and get agreement when it changes the user-visible contract.
- For urgent or narrowly scoped maintenance where a feature spec would be disproportionate, record the goal and verification criteria in the task or change description before editing.
- Preserve existing behavior outside the stated scope, follow repository conventions, and avoid unrelated cleanup.