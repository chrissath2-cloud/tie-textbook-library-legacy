# Athanas Inspires AI Textbook Library: Mtaala wa Zamani

Tanzania primary school textbooks of the **old curriculum (Mtaala wa Zamani)**, Standards III to VII, chapter by chapter, in forms that people and AI tools can open, read and cite by page.

**Website:** https://chrissath2-cloud.github.io/tie-textbook-library-legacy/

**For AI tools:** the [complete index](https://chrissath2-cloud.github.io/tie-textbook-library-legacy/index.json) lists every subject, medium, standard, book, chapter, ISBN, printed page range and address. [llms.txt](https://chrissath2-cloud.github.io/tie-textbook-library-legacy/llms.txt) is a short overview. When the website cannot be reached, the Markdown files in `content/` hold the same words.

**This library holds the old curriculum only.** Textbooks of the improved curriculum (Mtaala Ulioboreshwa) are refused.

**Owner:** start with [START-HERE.md](START-HERE.md). To add textbooks, use [docs/OWNER-CHECKLIST.md](docs/OWNER-CHECKLIST.md).

**AI assistants that prepare new books:** follow [docs/ONBOARDING-PROTOCOL.md](docs/ONBOARDING-PROTOCOL.md).

## How it works

- Every book has its own folder in `content/`. Its name and all its files begin with `legacy-`.
- `ledger/register.json` is the master register. Only a textbook that is approved there may enter.
- **ADD-PACKAGE** checks an update package on the owner’s computer and copies it only when everything is right. Git asks the same questions again before every upload.
- After every upload, **Check the library** runs by itself. It only checks.
- **Publish the library** runs only when the owner presses the button. Each published version gets a name such as `published/3`, so the owner can go back to it.
- **Check the live website** compares every page and file online with the last published version.
- The website shows how far the collection is. The numbers are counted from the books.

| Folder or file | What it is for |
| --- | --- |
| `ADD-PACKAGE.cmd` | The check before the upload, for Windows |
| `content/` | The books |
| `library.json` | Name, repository, curriculum rules, permission, search engine setting |
| `taxonomy.json` | Display names of subjects, levels, mediums, resource types and languages |
| `ledger/` | The master register, every identifier ever used, and the books taken off the site on purpose |
| `schemas/` | The rules for `book.json` |
| `site/` | Styles, colours, scripts and typeface of the website |
| `tools/` | The checks, the website builder, the onboarding tools and their tests |
| `docs/` | The guides |

## Rights

The textbooks are the copyright of the Tanzania Institute of Education (TIE). See [LICENSE-NOTICE.md](LICENSE-NOTICE.md). This repository is public. Private, draft or incomplete material must never be uploaded here.
