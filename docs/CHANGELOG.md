# Changes

## 1.1.2 (26 December 2026)

- A first setup that fails puts the folder back exactly as it was: an existing README stays, and no hook or identity record is left.
- The wording of the curriculum (`band`, `notice_en`, `notice_sw`) may change with an authorised record in `ledger/changes.json`. Everything else about the curriculum still never changes.

## 1.1.1 (26 December 2026)

Corrections after independent review.

- The check before every push looks at every commit complete, not only the newest one. A PDF outside the textbooks is refused.
- `id`, `repository` and `curriculum` are compared with the Git history and with a record kept on the owner's computer.
- A missing permission field now stops the check.
- The register must agree with the book in title, identifier and the checksums of the source PDFs (`source_sha256`).
- Removing a standard, textbook or subject needs a permanent record in `ledger/changes.json`.
- ADD-PACKAGE copies nothing until Git has been seen to run the check before pushing.

## 1.1.0 (26 December 2026)

The first version of the library for the old curriculum (Mtaala wa Zamani). It holds no textbook yet.

It uses the tools of the Athanas Inspires AI Textbook Library, version 1.0.2, with these additions:

- **Curriculum rules** in `library.json`: every identifier begins with `legacy-`, and only pupil’s books for Standards III to VII in editions up to 2022 may enter.
- **Master register** in `ledger/register.json`. A textbook enters only when two reviewers have confirmed it. The website shows the progress, counted from the books.
- **ADD-PACKAGE** and a check before every push. An update package names its library, repository and curriculum, and lists the files it replaces.
- **Permission**: no textbook can be packed, uploaded or published before the written permission was checked and recorded.
- **First upload** only when one subject is finished: every textbook is in the library or left out with a record.
- Every page, prompt, index, text file and citation names the old curriculum.
- Own colours and a band with MTAALA WA ZAMANI on every page.
- `new-shelf --mediums km` prepares the library for the Kiswahili medium.
