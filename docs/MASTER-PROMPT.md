# Master prompt for textbooks of the old curriculum

Copy one of these into a **new** Claude conversation and attach the ZIP with the textbook PDFs. The conversation must be able to run code and work with files.

## Short form

> Process these OLD CURRICULUM (Mtaala wa Zamani) textbooks according to the Athanas Inspires **Legacy** Textbook Onboarding Protocol and deliver the GitHub update package. The protocol is in my public repository: https://github.com/chrissath2-cloud/tie-textbook-library-legacy, file docs/ONBOARDING-PROTOCOL.md. Do not use any other repository.

## Full form

```
Process the attached OLD CURRICULUM (Mtaala wa Zamani) textbooks according to the Athanas Inspires Legacy Textbook Onboarding Protocol and deliver the GitHub update package.

1. Clone https://github.com/chrissath2-cloud/tie-textbook-library-legacy and read docs/ONBOARDING-PROTOCOL.md completely before you do anything else. Use only this repository. If you cannot reach it, ask me for the newest library ZIP. Do not rebuild the library or its tools from memory.
2. First check all PDFs of this batch for missing pages, and compare them with ledger/register.json. Tell me the result before you read any book.
3. Follow the protocol step by step with tools/onboard.py. Keep the work folder outside the repository.
4. Work in this order: Standard Seven, Six, Five, Four, Three. Finish one book completely before the next one.
5. Look at the picture of every page and compare it with the text. Never invent, correct or shorten the text of a book. Keep printed mistakes and note them.
6. Give me the folder “to-type” of the accuracy check as a ZIP. I will let ChatGPT do it in another conversation.
7. If a page is missing or cannot be read, look for an authentic copy with the same ISBN. If there is none, leave that book out, record the exclusion in the register, and tell me exactly which page is missing.
8. A textbook of the improved curriculum (Mtaala Ulioboreshwa) does not belong here. Tell me, and leave it out.
9. Do not change the website, the tools or books that are already in the library. Do not push or publish anything.
10. If the work does not fit into this conversation, finish the book, save the state with “onboard.py save”, and give me the progress file and what to write in the next conversation.
11. Work without asking for routine technical approvals. Ask me only about permission, a missing page, the register, or a medium or edition that cannot be seen in the book.

Deliver:
- the LEGACY_…_UPDATE_ONLY ZIP
- the LEGACY_…_PRIVATE_EVIDENCE ZIP
- a short report: books, pages, chapters, figures, result of the accuracy check, limits, and what was left out
- the steps from docs/OWNER-CHECKLIST.md that I have to do now
```

## To go on with saved work

Attach the progress file and the same textbook ZIP as before.

```
Go on with my OLD CURRICULUM textbook work according to docs/ONBOARDING-PROTOCOL.md in https://github.com/chrissath2-cloud/tie-textbook-library-legacy. Clone the repository, read the protocol completely, and use “onboard.py resume” with the attached progress file and textbook ZIP. Then run “onboard.py status” and finish the next book.
```

## For the accuracy check in ChatGPT

Attach the ZIP of the folder `to-type`.

```
The ZIP holds pictures of book pages and the file HOW-TO-TYPE.txt. Follow HOW-TO-TYPE.txt exactly. Type every page as it is printed, also the mistakes. Give me the text files in one ZIP.
```
