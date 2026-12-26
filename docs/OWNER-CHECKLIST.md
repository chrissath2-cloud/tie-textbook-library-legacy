# Adding textbooks of the old curriculum: checklist for the owner

You need no programming.

## 1. Send the books

- [ ] Put the original PDFs of **one subject and one medium** into a folder, Standards Three to Seven. Only pupil’s books of the old curriculum.
- [ ] Open each PDF and look quickly: is the cover there, the page with the ISBN, and the last page?
- [ ] Right-click the folder and choose **Compress to ZIP file**. No password. The names of the files do not matter.
- [ ] If the ZIP is too large to upload, make one ZIP for each book.
- [ ] Open a **new** Claude conversation, attach the ZIP and paste the prompt from [MASTER-PROMPT.md](MASTER-PROMPT.md).

Claude first tells you whether every book is complete. When a book is finished, you get a **progress** file. Keep it with the textbook ZIP, because you need both to go on. When the subject is finished, you get a file with **LEGACY** and **UPDATE_ONLY** in its name.

## 2. Put the books online

- [ ] In GitHub Desktop choose **tie-textbook-library-legacy** and press **Fetch origin**, and **Pull origin** if it appears.
- [ ] Menu **Repository**, then **Show in Explorer**.
- [ ] **Drag the ZIP onto ADD-PACKAGE.** Do not extract the ZIP.
- [ ] Wait for **ALL CHECKS PASSED**. If it says **NOTHING WAS COPIED**, stop, copy the message and send it to the Claude conversation that made the package.
- [ ] In GitHub Desktop write a short message, press **Commit to main**, then **Push origin**. Git checks everything once more before it uploads.
- [ ] On GitHub open **Actions** and wait for the green tick of **Check the library**.
- [ ] Choose **Publish the library**, press **Run workflow**, leave the text box empty. This is your approval.
- [ ] Wait ten minutes. Choose **Check the live website** and press **Run workflow**.
- [ ] Open the website and look at one chapter of each new book. The page must say **MTAALA WA ZAMANI**. Press **Copy AI prompt** and try it with one question.

The ZIP with **PRIVATE** in its name never goes to GitHub. Keep it with your backups.

## What you never do

- Never upload with **Add file** on the GitHub website. That way skips the checks on your computer.
- Never copy books by hand from one library into the other.
- Never upload the permission letter.
