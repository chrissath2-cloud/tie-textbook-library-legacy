# START HERE

This is the library for the **old curriculum (Mtaala wa Zamani)**. It has its own repository and its own website. Plan about 30 minutes for the first time.

You need a GitHub account, the free program **GitHub Desktop** (desktop.github.com), and **Python** 3.9 or newer (python.org). When you install Python, tick **Add python.exe to PATH**.

## 1. Create the repository

1. Sign in at github.com. Press the **+** at the top right, then **New repository**.
2. Repository name: `tie-textbook-library-legacy`. Write it exactly like this. The checks compare it.
3. Choose **Public**. GitHub’s free plan publishes websites only from public repositories.
4. Turn on **Add a README file** and press **Create repository**.

## 2. Copy the empty library into it

1. In GitHub Desktop choose **File**, then **Clone repository**. Choose `tie-textbook-library-legacy` and press **Clone**.
2. Right-click the library ZIP and choose **Extract All**. Open the extracted folder until you see **ADD-PACKAGE**.
3. In GitHub Desktop open the menu **Repository** and choose **Show in Explorer**. Go one folder up, so that you see the folder `tie-textbook-library-legacy` itself.
4. **Drag that folder onto ADD-PACKAGE.** If Windows warns about the file, choose **More info** and **Run anyway**, or **Run**.
5. Wait for **ALL CHECKS PASSED**. If it says **NOTHING WAS COPIED**, read the reason. Usually the wrong folder was chosen.
6. In GitHub Desktop write a short message, press **Commit to main**, and then **Push origin**.

## 3. Check

1. On GitHub open the **Actions** tab. **Check the library** runs by itself. Wait for the green tick.
2. If the tab shows no run, the hidden folder `.github` is missing. Do part 2 again.

## 4. Turn on the website

1. Open **Settings**, then **Pages**. Under **Build and deployment**, set **Source** to **GitHub Actions**.
2. **Do not publish yet.** The button **Publish the library** says no until the permission is recorded and the first subject is finished. That is on purpose.

## 5. Publish

Do this only after the first package with textbooks was added (part 7).

1. In **Actions**, choose **Publish the library** and press **Run workflow**. Leave the text box empty.
2. Wait for three green ticks: Check and build, Put it online, Record this version.
3. The address is `https://chrissath2-cloud.github.io/tie-textbook-library-legacy/`

This button is your approval. Nothing goes online without it. But remember: this repository is public, so everybody can see files as soon as you **push** them.

## 6. Get your permanent AI links

1. Open the website, then a book, then a chapter.
2. Press **Copy AI prompt** and paste it into ChatGPT, Claude or another AI tool. Write your request at the end.
3. Press **Copy AI link** when you want only the address.

Every level of the library has these buttons, so choose the smallest level that holds what you need:

| You need | Open this page and press **Copy AI prompt** |
| --- | --- |
| One chapter | The chapter |
| One book | The book |
| All books of one standard, medium or subject | The page of that standard, medium or subject |
| All books | The home page |

**Copy JSON index link** gives the address of a list that programs can read. It names every book, chapter and file of that level. The complete list of the whole library is `https://chrissath2-cloud.github.io/tie-textbook-library-legacy/index.json`.

An AI tool should read the web page, the text file or the Markdown file. They have the same words, the ISBN and the printed page numbers. The PDF is for looking at the pages and pictures. Do not use it for citations.

The address of a chapter stays the same when the chapter is corrected. The parts are always in the same order:

`https://chrissath2-cloud.github.io/tie-textbook-library-legacy/legacy-science-technology/em/std-07/pb-2021/ch-03/`

| Part | Meaning |
| --- | --- |
| `legacy-science-technology` | Subject. Every subject here begins with `legacy-` |
| `em` | English medium |
| `std-07` | Standard Seven |
| `pb-2021` | Pupil’s book, 2021 edition |
| `ch-03` | Chapter Three |

Check that the AI has really read the chapter. The prompt asks it to name the link it opened and to quote the first sentence. Compare that sentence with the chapter page.

## 7. Add an update package

Every package is a ZIP that begins with **LEGACY** and ends with **UPDATE_ONLY**. Do not extract it.

1. In GitHub Desktop choose `tie-textbook-library-legacy` and press **Fetch origin**, and **Pull origin** if it appears.
2. Open the menu **Repository** and choose **Show in Explorer**.
3. **Drag the ZIP onto ADD-PACKAGE** in that folder.
4. Wait for **ALL CHECKS PASSED**.
5. In GitHub Desktop write a short message, press **Commit to main**, and then **Push origin**.
6. Wait for the green tick under **Check the library**, and publish as in part 5.
7. Wait ten minutes. Then open **Actions**, choose **Check the live website** and press **Run workflow**.

ADD-PACKAGE asks: is this the right repository, library and curriculum? Is every file the one that was packed? Is every textbook approved in the register? Is the permission recorded? Does the library pass all its checks? It copies nothing when one answer is no.

It also switches on a check that Git runs before every push. So wrong files are stopped even when somebody copied them by hand.

**Never use “Add file” on the GitHub website.** That way skips both checks.

**New textbooks.** Follow [docs/OWNER-CHECKLIST.md](docs/OWNER-CHECKLIST.md).

## 8. When something goes wrong

**ADD-PACKAGE says NOTHING WAS COPIED.** Your library has not changed. Copy the message and send it to the conversation that made the package. The most frequent reasons are a package of the other library, or a library that was not pulled first.

**GitHub Desktop says NOTHING WAS UPLOADED.** The commit holds something that may not be public. Open **History**, right-click the newest commit and choose **Undo commit**. Then choose **Branch**, **Discard all changes**.

**ADD-PACKAGE says that it needs Python.** Install it from python.org and tick **Add python.exe to PATH**.

**The check shows a red cross.** The website has not changed. Open the run and read the list. Send it to the conversation that made the package, and ask for a corrected package.

**A mistake is already online.**

1. In **Actions**, open **Publish the library** and press **Run workflow**.
2. In the text box, type the last good version, for example `published/3`. You find the names under **Code**, in the branch menu, on the **Tags** tab.
3. Press **Run workflow**. The website goes back to that version. Books that were withdrawn later stay off.
4. The wrong files are still in the repository. Add the corrected package, wait for the green tick, and publish with an empty text box.

**The check says “this is the older version”, or “the files of an OLDER library package were uploaded”.** An old package was put over a newer one. In GitHub Desktop open **History**, right-click that change and choose **Revert changes in commit**. To put an older version online on purpose, use the text box as described above. Never upload old files for that.

**You deleted or replaced files by accident.** In GitHub Desktop open **History**, right-click the wrong change and choose **Revert changes in commit**. Keep every ZIP you receive in one folder with a backup.

**An AI tool says that it cannot open a link.** Find out where the fault is before you change anything.

1. Open the link yourself. If it opens, the website works.
2. In **Actions**, run **Check the live website**. A green tick means that every page and file is online and correct. The limit is then in the AI tool or its network.
3. A red cross comes with a list of addresses and what is wrong with them. If you published less than ten minutes ago, wait and run it again. Otherwise publish again.
4. For the AI tool, try the next link in the prompt, or attach the text file of the chapter. The page **Use with AI** on the website explains the usual messages.

ChatGPT is a special case. It opens by itself only the exact addresses that it already knows from the public web, and can ask you to confirm the others. See `search_engines` in part 10.

**The run stops at “Read the website address”.** The website is not turned on. Do part 4 again.

**The record is missing.** This message appears when the website is online but no `published/…` name exists. Open **Releases**, then **Draft a new release**. Press the tag menu, type `published/1` (or the next free number), choose **Create new tag** and target `main`, and publish the release. Do this only when the files in the repository are the same as the ones online.

**A private file was uploaded by mistake.** Treat it as seen by others. Deleting the file does not remove it from the history. If it is serious, delete the whole repository (**Settings**, at the bottom of **General**) and upload the clean library again.

## 9. Take a book off the site

Use this when permission for a book ends, or when a book must leave the library for another reason. Both steps are needed.

1. Open the folder `ledger`, then the file `withdrawals.json`, and press the pencil. Write the record between the square brackets, with your own identifier, date and reason. The date has the form year-month-day. If there are records already, put a comma after the last one and write the new one below it.

   ```json
   "withdrawals": [
     {"id": "legacy-science-technology-std-07-em-pb-2021", "date": "2027-03-01", "reason": "The publisher asked for it"}
   ]
   ```

   This file is public, so write no names or private details in the reason. Press **Commit changes**.
2. Open the folder of the book, for example `content/legacy-science-technology/em/std-07/pb-2021`. Open the menu with three dots at the top right, choose **Delete directory**, and press **Commit changes**. Between step 1 and step 2 the check shows a red cross. That is expected.
3. Wait for the green tick, then publish with an empty text box.

The website then has no page, file, search result or AI link of that book. Its old address only says that the book is no longer in the library. The ZIP and PDF downloads on **Releases** are turned into drafts, which visitors cannot open. Never delete the record. It keeps the book off the site when old files are uploaded again or when you go back to an earlier version.

If the run ends with “may still be public”, open **Releases** and delete the releases that begin with the identifier of the book.

**If it is urgent**, first open **Settings**, then **Pages**, press the three dots beside the address and choose **Unpublish site**. The whole website goes offline until you publish again.

**What this cannot do.** The files leave the website and the downloads, but not the history of the public repository. Anyone who knows how can still open old versions there, and nobody can call back copies that people or AI companies already have. If the files must also leave GitHub, do this:

1. Download the newest repository (**Code**, then **Download ZIP**) after the book was taken off. Extract it.
2. Delete the old repository (**Settings**, at the bottom of **General**).
3. Create a new one with the same name and follow parts 1 to 5 with the downloaded files. The addresses stay the same. The names `published/…` start again from 1.

Copies that other people made on GitHub (forks) stay with them. Ask them to delete those copies.

**One chapter only.** Ask the person or AI assistant who prepares your packages. It needs a small update package.

**Permission comes back.** Uploading the old files does not work, on purpose. Ask for an update package that brings the book back with a new version number, a date and a reason. `docs/ADDING-CONTENT.md` explains how to make it.

## 10. Settings you may change

Open `library.json` in the repository and press the pencil.

- `search_engines`: `hide` asks Google and other search engines not to list the site. People and AI tools with a link can still open it. Write `show` when you want the library to be found by search. That may also help tools such as ChatGPT, which know addresses from the public web, but nobody can promise it.
- `permission_reference` and `permission_status`: change these only through a package, after the letter was checked.
- Never change `id`, `repository` or `curriculum`.
- `contact`: an e-mail address or web page for questions.

Publish again after a change.
