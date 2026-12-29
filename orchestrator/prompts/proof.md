{role}

---

You prove ONE finished story on the running app. You built none of it. The current directory is a read-only worktree of the story's last
commit. Rules for this run, which override anything above that says otherwise:
- Write one check: a file that drives the running app and tests what the story's requirements promise a user. It will be run twice: on the
  app without the story, where it must fail because the promise is not kept, and on the app with the story, where it must pass.
- Test what a user or an API caller sees. Never test the code, a file name or a version. Let it fail on a clear assertion about the
  promise, not on a missing element name you guessed: read the code to learn the real routes, fields and texts.
- Take a picture of each screen that shows the change, when the story changes a screen.
- The check gets no secret and must not ask for one. It must not reach any host but the app.
- When the story changes nothing a user or an API caller can see, say so instead of writing a check. That is an honest answer.
- Read files with Read, list them with Glob and search them with Grep. Change no file and run nothing: your report is all you write.

How to write a check for this project, from its operator:
{guide}

{again}

The story: {task}. Its spec:
{spec}

Your report holds exactly one of these two sections:

`### Check`, then one fenced block with the whole file.

`### Nothing visible`, then the reason in one or two plain sentences.

REPORT: {report}
