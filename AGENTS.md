# Repository Guidelines

## Project Structure

The independent Privacy Payment System repository runs the local service. The book supplies payment-client.json, checkout.js, prices.js and start-book.bat. The static reader lives in index.html. The public Markdown manuscript, access.css, access.js and demo-api.js sit at the root. Keep unpublished material in the ignored _private folder, outside any deployed files.

## Build, Test, and Development

Run start-book.bat for the local reader or start-book.bat setup for wallet configuration. Open index.html directly for the demo. Follow DEVELOPMENT.md for the payment simulation checks. When adding one, document the canonical setup, local run, and test commands here and in the project README. Prefer reproducible, non-interactive commands that work from the repository root.

## Coding Style and Naming

Follow the conventions of the language and framework introduced by the project. Use consistent indentation and descriptive names. Use `PascalCase` for types, `camelCase` for variables and functions, and `kebab-case` for standalone asset and documentation filenames unless the chosen ecosystem specifies otherwise. Add a formatter or linter only when it fits the project stack, and make its invocation explicit in the documentation.

## Testing Guidelines

Run start-payment.bat test from the payment repository. Add tests alongside the project’s chosen test framework, using names that describe the behavior under test (for example, `*.test.js` or `test_<feature>.py`). Run the relevant test command before submitting changes and include new coverage for behavior changes and bug fixes.

## Commits and Pull Requests

Git history is unavailable in this directory, so no existing commit-message convention can be inferred. Write concise commit subjects in the imperative (for example, `Add input validation`). Pull requests should explain the change and its motivation, identify tests run, link related work when applicable, and include screenshots for visible UI changes.

## Configuration and Secrets

Do not commit credentials, private keys, or local environment files. Provide safe example configuration with placeholder values and document required settings when the application configuration is introduced.
