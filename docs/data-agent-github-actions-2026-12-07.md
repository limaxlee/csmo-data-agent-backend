# Data agent: building and deploying with GitHub Actions

Written 2026-12-07. It continues `docs/data-agent-kubernetes-deploy-2026-11-26.md`, which this
text calls "the deploy guide".

**Where this starts from.** On 2026-12-07 you told me that everything is deployed to
production and works, and you showed me the folder `deploy/argocd/` of the company repo. What
I took from it:

- Production runs backend `2026.12.07-f95e755` and frontend `2026.12.07-d191b68`. Its
  forwarding rule is switched on, so `https://dice.gtrai.sec.samsung.net/data-agent` is served
  by the cluster.
- Stage still has the four tags of 2026-12-02. Production is newer than stage today. That
  matters once, in Part I.
- Both Argo CD Applications are synced by hand.
- Every pod is tied to the node `gpu08`.

**The step names continue the deploy guide.** Its parts are A to D and its checks are 1 to 8.
This guide has parts E to I and checks 9 to 12. A name like "F3" then means one step only,
whichever guide you have open.

No key, token or password is written here. Where one is needed, the text says where it comes
from.

## Contents

- [The short version](#the-short-version)
- [How the pieces work together](#how-the-pieces-work-together)
- [Words used](#words-used)
- [How the defect agent does it, and what the data agent copies](#how-the-defect-agent-does-it-and-what-the-data-agent-copies)
- [What you do today and what you will do](#what-you-do-today-and-what-you-will-do)
- [All names in one place](#all-names-in-one-place)
- [Decisions I made, and why](#decisions-i-made-and-why)
- [Before you start: four checks](#before-you-start-four-checks)
- [Part E: the keys](#part-e-the-keys)
- [Part F: the backend repo](#part-f-the-backend-repo)
- [Part G: the other three repos](#part-g-the-other-three-repos)
- [Part H: stage follows by itself](#part-h-stage-follows-by-itself)
- [Part I: production with one button](#part-i-production-with-one-button)
- [Later: everyday use](#later-everyday-use)
- [If something goes wrong](#if-something-goes-wrong)
- [What I could not check from here](#what-i-could-not-check-from-here)
- [What is still open after this](#what-is-still-open-after-this)
- [Appendix: every file](#appendix-every-file)

---

## The short version

Today a new version costs you a login on `10.240.35.180`, a `git pull`, four or five pieces of
commands, and two edits of a file on `master`, each followed by a Sync. After this guide it is:

1. You push code to `master` of a repo.
2. GitHub builds the image, pushes it to the registry and writes the new tag into the stage
   settings file. Argo CD brings it to stage. You do nothing in this step.
3. You test on `https://stage.gtrai.sec.samsung.net/data-agent`.
4. You press one button in GitHub, "Promote to production", and then `SYNC` on
   `data-agent-prod` in Argo CD.

The server `10.240.35.180` is not needed for a new version any more, and you no longer edit
`master` by hand for one.

**Will it be difficult?** No. The work is small:

- six small text files, put into four repos,
- three keys, stored in each of the four repos,
- one switch in Argo CD.

All six files are written. They are in this repo, in `deploy/ci/` and `deploy/github-actions/`,
and in full in the [appendix](#appendix-every-file). No program code changes, no `Dockerfile`
changes, and the chart in `deploy/argocd/` stays as it is.

What I cannot promise is something I cannot see from here: whether your four repos may use
the company's build machines the way the defect agent's repos do. The
[four checks](#before-you-start-four-checks) look at that, and the first run (F3) proves it.
A run that fails changes nothing that runs. It stops before it writes a tag. At worst an
image that nobody uses is left in the registry.

The work, in order:

1. **Part E.** Store the keys in the four repos.
2. **Part F.** The backend repo: add one script and one workflow, run it once with the button,
   and bring the result to stage by hand.
3. **Part G.** The same for the frontend and the two MCP servers. One file each.
4. **Part H.** Tell Argo CD to sync stage by itself.
5. **Part I.** Add the button for production, and use it once.

You can stop after any part. What is done by then keeps working, and everything else is done
by hand as before.

---

## How the pieces work together

1. A **workflow** is a text file in a repo, in the folder `.github/workflows/`. It is a list
   of steps. GitHub runs the steps. This part of GitHub is called **GitHub Actions**.
2. The steps run on a **build machine** of the company (GitHub calls it a "runner"). It is a
   machine that waits for work. It has Docker, Git and Python, and nothing of yours. Every run
   starts by downloading your code.
3. A workflow starts for a reason that is written in its file. Here there are two: a push to
   `master`, or the button `Run workflow` on the repo's "Actions" page.
4. The workflow **Publish** does what you did by hand in Part A of the deploy guide, in the
   same order: get the code, build the image, look into it, push it. Then it does what you
   did with the pencil: it writes the new tag into the stage settings file on `master` of
   the backend repo. That is a normal commit, made under the name `data-agent-ci`.
5. Nothing else changes about the deployment. Git is still the source of truth, and Argo CD
   still reads `deploy/argocd/` on `master`. GitHub Actions never talks to the cluster. It
   only changes a line in Git, as you did.
6. For stage, Argo CD notices the new commit and syncs by itself (after Part H). For
   production, a second workflow, **Promote to production**, copies the tags from the stage
   file into the production file. It has a button and never starts by itself. The Sync of
   production stays a button you press in Argo CD.
7. The keys are not in the workflow files. They are stored in the repo's settings as
   **repository secrets**, and the workflow refers to them by name.

```
You: git push to master of one of the four repos     (or the button "Run workflow")
   |
   v
GitHub Actions: workflow "Publish" of that repo, on a build machine of the company
   |   1. get the code                      what "git pull" and "git clone" did
   |   2. build the image                   docker build
   |   3. look into the image               docker run ... cat config.yaml
   |   4. push it to the registry           docker push
   |   5. write the tag into                what the pencil did
   |      deploy/argocd/environments/stage/data-agent.yaml
   |      on branch master of the backend repo
   v
Argo CD, data-agent-stage: sees the new commit and syncs by itself       (after Part H)
   v
https://stage.gtrai.sec.samsung.net/data-agent runs the new version.     You test.


You: button "Run workflow" of "Promote to production", in the backend repo
   |   copies the tags of the stage file into    what the pencil did
   |   deploy/argocd/environments/production/data-agent.yaml
   v
You: Argo CD, data-agent-prod: REFRESH, DIFF, SYNC                       (stays by hand)
   v
https://dice.gtrai.sec.samsung.net/data-agent runs the new version.
```

---

## Words used

| Word | Meaning |
|---|---|
| GitHub Actions | The part of GitHub that runs workflows. Every repo has a tab "Actions" for it |
| Workflow | A text file in `.github/workflows/` that lists steps. This guide has two kinds: `Publish` and `Promote to production` |
| Run | One execution of a workflow. Each run has a page with its steps and their output |
| Step | One line of work in a run, for example "Build the image". Green tick: done. Red cross: failed, and the run stops there. Grey: left out on purpose |
| Build machine (runner) | A machine of the company that executes the steps. A workflow names the kind it wants by labels. Here: `code-linux` and `code-xlarge`, the ones the defect agent uses |
| Ready-made step (action) | A step somebody else wrote, used by name, for example `actions/checkout@v4` ("download the code") |
| Repository secret | A key or password stored in a repo's settings, under a name. A workflow can use it, nobody can read it back, and GitHub replaces it by `***` in every output. Not the same thing as the Kubernetes Secret of the deploy guide, which lives in the cluster |
| Token (personal access token) | A key that GitHub makes for your account. A program that shows it may do what the token allows, as you. Here: write a commit into the backend repo |
| `Run workflow` | The button that starts a workflow by hand. It is on the "Actions" page, after you click the workflow's name in the left list |
| Summary | The first page of a run. The workflows of this guide write their result there |
| Auto-sync | A switch of an Argo CD Application: sync by itself whenever Git changes, without the `SYNC` button |
| Promote | Give production the version that stage has |
| `[skip ci]` | Words in a commit message. They tell GitHub to start no workflow for that commit |
| Image, tag, registry, values file, Sync | As in the deploy guide. This guide calls a values file a "settings file" as well |

---

## How the defect agent does it, and what the data agent copies

Read from two files you gave me: `defect-studio-backend-service/.github/workflows/deploy-publish.yaml`
and `argocd-application-repository/.github/workflows/deploy-production.yaml`. The first one
is the model for this guide. It works in your company today, so everything I took from it is
known to work there.

| | Defect agent | Data agent |
|---|---|---|
| Starts on | A push to `main` that changes code, or the button | A push to `master` that changes code, or the button |
| Build machines | `[code-linux, code-xlarge]` | The same |
| Ready-made steps | `actions/checkout@v4`, `code-actions/docker-setup-buildx-action@v3`, `code-actions/docker-login-action@v1`, `code-actions/docker-build-push-action@v5` | The same four, in the same versions |
| Keys for the registry | Repository secrets `DOCKER_USERNAME`, `DOCKER_PASSWORD` | The same names |
| Key for writing the tag | Repository secret `GITOPS_REPO_TOKEN` | The same name |
| Tag | The date, then the commit | The same form, as in Part A |
| Where the tag is written | `environments/stage/defect-studio.yaml` in its own repo for deployment files | `deploy/argocd/environments/stage/data-agent.yaml` in the backend repo |
| Stage | Argo CD syncs by itself | The same, after Part H |
| Production | A long workflow: it asks Argo CD what stage runs, builds the frontend again, makes a version number, commits, syncs through Argo CD, tests the address, and publishes releases in three repos | One button that copies the tags. You press `SYNC` yourself |

Four differences, each on purpose:

- **Production is simpler.** The defect agent's production workflow needs a key for Argo CD,
  a program downloaded from the company's file store, and a helper script in its repo. None
  of that exists for the data agent, and each piece is something that can break. Copying
  four lines and pressing `SYNC` needs none of it.
- **The image is looked into before it is pushed**, as you did by hand in Part A. The defect
  agent's `Publish Backend` pushes without looking.
- **A switch the defect agent has is left out.** Its workflow stops at once unless a
  variable named `ENABLE_INTERNAL_MIRROR` is set in the repo, so that it does nothing in a
  copy of the repo elsewhere. The data agent's files reach the same without a setting: on
  `github.com` the job is skipped.
- **The settings files are in a code repo.** For the defect agent they are in a repo of their
  own. For the data agent the backend's workflow writes into the repo it lives in, so it must
  not start itself again. Decisions, point 6 says how that is prevented.

---

## What you do today and what you will do

For one new version of one program, from the code change to production:

| | Today | After this guide |
|---|---|---|
| 1 | Push the code to the company repo | Push the code to the company repo |
| 2 | Log in on `10.240.35.180`, `git pull` in the code folder | Nothing |
| 3 | The pieces of A2, A3, A4 or A5: prepare, build, look, push | Nothing. `Publish` does them |
| 4 | Write the tag down. Put it into the stage file on `master` with the pencil | Nothing. `Publish` writes it |
| 5 | Argo CD, `data-agent-stage`: `REFRESH`, `DIFF`, `SYNC` | Nothing. Argo CD syncs stage by itself |
| 6 | Test on stage | Test on stage |
| 7 | Put the same tag into the production file on `master` with the pencil | Press `Run workflow` of `Promote to production` |
| 8 | Argo CD, `data-agent-prod`: `REFRESH`, `DIFF`, `SYNC` | The same. This stays by hand |

Steps 2 to 5 run without you. I cannot say how long they take before the first run. The
build is the long part, and the build machines are not the server.

What does not change: the chart, the two settings files and their place, the two Argo CD
Applications, the Kubernetes Secrets, the doors, the databases. A changed setting is still a
line you change on `master` with the pencil.

---

## All names in one place

| Thing | Value |
|---|---|
| The four repos | The backend repo `GT8-AutomationVision/cosmo-data-agent-backend`, and the repos of the frontend, the MongoDB MCP server and the Milvus MCP server on the company GitHub |
| Workflow `Publish` | One in each of the four repos, as the file `.github/workflows/publish.yaml` |
| Workflow `Promote to production` | Only in the backend repo, as the file `.github/workflows/promote-production.yaml` |
| The script that writes tags | `deploy/ci/set_image_tag.py`, on branch `master` of the backend repo. All five workflows use that one copy |
| Repository secrets, in each of the four repos | `DOCKER_USERNAME`, `DOCKER_PASSWORD`, `GITOPS_REPO_TOKEN` |
| Build machines | The labels `code-linux` and `code-xlarge` |
| File that `Publish` changes | `deploy/argocd/environments/stage/data-agent.yaml`, and in it one `tag:` line |
| File that `Promote to production` changes | `deploy/argocd/environments/production/data-agent.yaml`, and in it up to four `tag:` lines |
| Who makes these commits | The name `data-agent-ci`. It is only a name on the commit. The commit is pushed with your token |
| Their messages | `[deploy] stage backend image 2026.12.08-1a2b3c4 [skip ci]` and `[deploy] production gets the stage version of: all [skip ci]` |
| Tag of an image | The date in Korea, a hyphen, the first seven characters of the commit: `2026.12.08-1a2b3c4` |
| Registry and image names | Unchanged: `dice-docker-local.bart.sec.samsung.net/` with `cosmo-data-agent-backend`, `cosmo-data-agent-frontend`, `cosmo-mongodb-mcp-server`, `cosmo-milvus-mcp-server` |
| Argo CD Applications | Unchanged: `data-agent-stage` and `data-agent-prod` |

Which block of the settings files belongs to which repo:

| Repo | Block | Line inside the image's `config.yaml` |
|---|---|---|
| Backend | `backend:` | `server_port: 18080` |
| Frontend | `frontend:` | None. The frontend image has no `config.yaml` |
| MongoDB MCP server | `mongodbMcp:` | `server_port: 10420` |
| Milvus MCP server | `milvusMcp:` | `server_port: 10422` |

Where the six files are on this PC, and where each one goes:

| File in this repo | Goes into | As |
|---|---|---|
| `deploy/ci/set_image_tag.py` | Backend repo | `deploy/ci/set_image_tag.py`, the same path |
| `deploy/github-actions/backend/publish.yaml` | Backend repo | `.github/workflows/publish.yaml` |
| `deploy/github-actions/backend/promote-production.yaml` | Backend repo | `.github/workflows/promote-production.yaml` |
| `deploy/github-actions/frontend/publish.yaml` | Frontend repo | `.github/workflows/publish.yaml` |
| `deploy/github-actions/mongodb-mcp/publish.yaml` | Repo of the MongoDB MCP server | `.github/workflows/publish.yaml` |
| `deploy/github-actions/milvus-mcp/publish.yaml` | Repo of the Milvus MCP server | `.github/workflows/publish.yaml` |

The folder `deploy/github-actions/` is only a place to keep the text, like
`deploy/argocd/applications/`. GitHub does not read it. GitHub reads `.github/workflows/`
and nothing else. If a file there and its copy here ever differ, the one in
`.github/workflows/` of the company repo is the one that runs.

---

## Decisions I made, and why

One way again, not a list of options.

1. **One workflow per repo, with the same name and the same steps.** `Publish` in each of the
   four repos. The three Python ones differ only in a few lines with names. A push to one
   repo builds that one image and changes that one tag. The other three programs are not
   touched and not restarted.

2. **The image is built exactly as in Part A.** The `Dockerfile` of each repo is used
   unchanged. The three Python images get the same build folder as on the server: the code
   in a folder of its own, a `config.yaml` of one line beside it, and the same list of things
   that stay out. The tag has the same form. An image built by GitHub and one built by hand
   from the same commit are made from the same code, by the same `Dockerfile`, with the same
   things left out.

   One thing follows from that. The build machine only has what is committed in the company
   repo. A file that lies in a folder on the server and was never committed is missing there.
   Check 12 looks for such files.

3. **The image is looked into before it is pushed.** For the Python images: the `config.yaml`
   inside must be the one line, and the folder `tests` must be absent, which shows that the
   list of things to keep out was used. For the frontend: `server.js` must be there and
   `.env` must not. If a look fails, the run stops and nothing is pushed. The content of a
   `config.yaml` is never printed, in case it is the wrong one.

4. **A tag that is in the registry is not built again.** The deploy guide has the rule that a
   tag is never reused for other content. If the same commit was built on the same day
   already, `Publish` skips the build and only writes the tag. That is what happens when you
   press `Re-run jobs` on a run, or the button twice in one of the three other repos. In the
   backend repo the button builds every time, because each run ends with a commit to
   `master`, and the next run then sees a new commit. That costs a few minutes and harms
   nothing.

5. **`Publish` writes into the stage file only.** It never touches the production file. A
   push to `master` can therefore not change production, whatever it contains.

6. **The backend's workflow cannot start itself again.** It writes a commit into the repo it
   lives in, and a push to `master` is what starts it. Two things stop the circle, each one
   enough on its own:
   - A push that changes only files under `deploy/` starts no build. That is the line
     `'deploy/**'` in the workflow file. Do not remove it.
   - The commit message ends with `[skip ci]`, which tells GitHub to start no workflow for
     it.

   The same first rule means that your own edits with the pencil in `deploy/argocd/` start no
   build either. Neither does a change that touches only `docs/`, `tests/` or `.md` files.

7. **One small script writes the tags, and all five workflows use it.** It is
   `deploy/ci/set_image_tag.py`, on `master` of the backend repo. It changes the `tag:` line
   of one block and leaves every other line and every comment as it is. The defect agent
   keeps such a script inside each workflow file. With five workflows that would be five
   copies to keep equal.

8. **Stage is synced by Argo CD itself.** The deploy guide kept stage by hand "so that nothing
   happens before you press the button". That was right for the first deployment. Now it is
   the last click between a push and a test, and it decides nothing: stage is the place for
   trying. The defect agent's stage works the same way. Two switches beside it stay off:
   Argo CD does not delete objects by itself, and it does not undo changes made by hand in
   the cluster.

   The price: with this switch on, `master` is live for stage. A change to the chart on
   `master` reaches stage within minutes, not at the next Sync you choose. If you would
   rather keep pressing `SYNC` on stage, leave Part H out. Everything else works the same.

9. **Production keeps two actions by a person**: the button in GitHub, and `SYNC` in Argo CD.
   The button changes Git only. Between the two you see in `DIFF` exactly what will change,
   and nothing happens until you press `SYNC`. A new backend interrupts running answers for
   about a minute (deploy guide, Decisions, point 8), so the moment should be yours to choose.

10. **The production button copies from stage. It does not take a tag you type.** What goes
    to production is what stage runs, so it is what you tested. It also refuses to move
    production to an older version: if the date in a stage tag is earlier than the date in
    the production tag, it stops and changes nothing. A tick box overrides that for the case
    that you go back on purpose. Today this protection would fire, because stage is on
    2026-12-02 and production on 2026-12-07. After Parts F and G stage is the newer one.

11. **The keys.** Three repository secrets with the names the defect agent uses. The one that
    writes the tag is a personal access token of your account, as you may have made one for
    Argo CD in B3. It is the simplest thing that works, and it has two weak points, both in
    [What is still open](#what-is-still-open-after-this): it ends on a date, and it can do
    more than this job needs.

12. **The workflows run no tests.** They build what is on `master`. Running `pytest` first
    would be a good next step, but one test of the backend fails today for a reason that has
    nothing to do with deploying, and it would block every build.

13. **Nothing is taken away.** Building by hand as in Part A still works, and so does the
    pencil. A tag is a tag, whoever wrote it.

---

## Before you start: four checks

Each takes a few minutes. They are about permissions and about what is committed, which are
the two things I cannot see from here.

**Results:** none yet.

| Check | Result |
|---|---|
| 9. The four repos | |
| 10. The build machines | |
| 11. The registry keys | |
| 12. Is everything committed? | |

### Check 9. Do the four repos have Actions, and may you change their settings?

Open each of the four repos on the company GitHub and fill in this table:

| Repo | Is there a tab "Actions"? | Is there a tab "Settings"? | Name of the branch shown at the top left of the file list |
|---|---|---|---|
| Backend | | | `master` |
| Frontend | | | |
| MongoDB MCP server | | | |
| Milvus MCP server | | | |

- **No tab "Actions":** Actions is switched off for that repo. If you have "Settings": open
  it, then "Actions", "General", and choose "Allow all actions and reusable workflows". If
  that choice is greyed out, the organization decides it, and the person who looks after
  `GT8-AutomationVision` has to allow it.
- **No tab "Settings":** you can change the code but not the settings, so you cannot store
  keys (Part E). Somebody who has the tab has to do Part E for that repo, or make you an
  admin of it.
- **The branch name:** the three `Publish` files for the other repos start on a push to
  `master` or to `main`, whichever the repo has. If a repo's branch has another name, tell
  me, or change the two lines under `branches:` in its file.

### Check 10. May these repos use the company's build machines?

This is the check that matters most, and it has no page that answers it for certain. Two
looks help:

1. In the backend repo: "Settings", "Actions", "Runners". If machines are listed there and
   their labels include `code-linux` and `code-xlarge`, the answer is yes.
2. If the list is empty, that proves nothing, because machines that belong to the whole
   organization are often not shown on this page. Open the same page in a repo of the defect
   agent, for example `defect-studio-backend-service`. If it looks the same there, the data
   agent repos are probably in the same position as the defect agent's.

The proof is the first run, in F3. A run whose only job stays yellow with the words "Waiting
for a runner to pick up this job" for more than ten minutes means: no. Then somebody who
looks after the organization's build machines has to allow them for the four repos. To tell
that person which machines you mean, open any finished run of `Publish Backend` in the
defect agent's repo, click its job, and open the first line, "Set up job". It names the
machine and its group.

### Check 11. Are the registry keys there already?

An organization can give a key to all of its repos at once. If yours did, half of Part E is
done.

In the backend repo: "Settings", then "Secrets and variables", then "Actions". On an older
GitHub the menu is called "Secrets".

Look for a list named "Organization secrets" on that page.

- `DOCKER_USERNAME` and `DOCKER_PASSWORD` are both listed: skip E1 for every repo that shows
  them. Look at this page in each of the four repos, because an organization can share a key
  with some repos only.
- They are not listed, or there is no such list: do E1.

A `GITOPS_REPO_TOKEN` in that list is the defect agent's. It was made for the defect agent's
repo, and I do not know whether it may write into yours. Make your own in E2. A repository
secret with the same name wins over the organization's.

### Check 12. Is everything the builds need committed?

One paste on the server `10.240.35.180`. It only reads. It is one long line:

```bash
for d in data-agent-backend/cosmo-data-agent-backend mongodb-mcp-server/cosmo-mongodb-mcp-server milvus-mcp-server/cosmo-milvus-mcp-server data-agent-frontend/cosmo-data-agent-frontend; do echo "== $d"; git -C /home/cosmo/projects/$d status --short --branch; echo "in Git: $(git -C /home/cosmo/projects/$d ls-files Dockerfile .dockerignore | tr '\n' ' ')"; done
```

For each of the four code folders it prints the branch, the files that differ from what is
committed, and whether the `Dockerfile` is part of the repo.

**You should see**, four times, something like:

```
== data-agent-backend/cosmo-data-agent-backend
## master...origin/master
 M config.yaml
in Git: Dockerfile
```

How to read it:

| What you see | Meaning | What to do |
|---|---|---|
| `## master...origin/master` and nothing behind it | The folder is on branch `master` and has what the company repo had at your last `git pull` | Nothing. The name before the dots is the branch for Check 9 |
| The same line ends with `[ahead 2]` | Two commits exist on the server only. The build machine will not have them | Push them to the company repo |
| The same line ends with `[behind 3]` | The company repo is newer than this folder | Nothing |
| ` M config.yaml`, in a Python folder | The settings file of the server | Nothing. It never goes into an image |
| Another line with ` M` or `??`, in a Python folder | A changed or new file that is not committed. The images you built by hand did not have it either, because A2 to A4 copied committed code only | Nothing, unless it is code the program needs. Then commit and push it |
| A line with ` M` or `??`, in the frontend folder | **Look at these.** A5 built from the folder as it was, so the image that runs today contains these files. The build machine will not have them | If the program needs the file, for example a picture under `src/`: commit and push it. Otherwise nothing |
| `in Git: Dockerfile`, and for the frontend `in Git: .dockerignore Dockerfile` | The files are in the repo | Nothing |
| `in Git:` with nothing behind it, in a Python folder | The `Dockerfile` lies beside the code folder only, where A2 to A4 took it from | Put it into the repo: on the repo's web page, "Add file", "Create new file", name `Dockerfile`, and as content what `cat /home/cosmo/projects/data-agent-backend/Dockerfile` prints (for the other two, the folder of that program). Commit to the branch of Check 9 |
| Frontend: `in Git: Dockerfile` without `.dockerignore` | The frontend repo has no list of things to keep out of its image | Add a file `.dockerignore` to the frontend repo with these seven lines: `.git`, `node_modules`, `.next`, `.env`, `.env.*`, `!.env.example`, `dev` |
| `detected dubious ownership` | The folder belongs to another Linux user | Run the one `git config` line that the message itself prints, then paste again |

---

## Part E: the keys

`Publish` needs three keys, and `Promote to production` needs the third of them. They are
stored as repository secrets, in each of the four repos, under the same three names.

| Name | What it is | Who uses it |
|---|---|---|
| `DOCKER_USERNAME` | The user name for the registry | `Publish`, to push the image |
| `DOCKER_PASSWORD` | The key for the registry | `Publish`, to push the image |
| `GITOPS_REPO_TOKEN` | A token that may write into the backend repo | `Publish` and `Promote to production`, to change a tag in Git |

**How to store a repository secret.** In the repo: "Settings", "Secrets and variables",
"Actions", the button "New repository secret". Type the name exactly as in the table, paste
the value into the box "Secret", press "Add secret".

Three things to know:

- GitHub never shows the value again. You can only replace it ("Update") or delete it.
- A name written differently, for example in small letters, is another secret. The workflow
  then says that the key is missing.
- Take care that no space or line break comes along at the end when you paste.

### E1. The registry keys

Skip this for every repo where Check 11 found both names under "Organization secrets".

In each of the four repos, store two secrets:

| Name | Value |
|---|---|
| `DOCKER_USERNAME` | The user name you used for `docker login` in Check 1 of the deploy guide |
| `DOCKER_PASSWORD` | The key you used as the password there. Not your Knox password |

That account has pushed all four images before (2026-12-02), so it may write to the registry.

**You should see:** both names in the list "Repository secrets", in all four repos.

### E2. Make the token that writes the tags

1. On the company GitHub, click your picture at the top right, "Settings", "Developer
   settings", "Personal access tokens". If there are two kinds, take "Tokens (classic)".
   Press "Generate new token".
2. Fill in:

   | Field | Value |
   |---|---|
   | Note | `data-agent-ci` |
   | Expiration | The longest your company allows |
   | Scopes | Tick `repo`. Nothing else |

3. Press "Generate token" and copy it. GitHub shows it only once.

Write the date on which it ends into your calendar. On that day every `Publish` and the
production button stop working until you make a new one
([The token ran out](#the-token-ran-out)).

The token is a key to every repo you can change. Do not put it into a file, a chat or a
message to me. It belongs in the next step and nowhere else.

### E3. Store the token in the four repos

In each of the four repos, store one more secret, as described at the start of Part E:

| Name | Value |
|---|---|
| `GITOPS_REPO_TOKEN` | The token from E2 |

**You should see:** in each of the four repos, the three names `DOCKER_USERNAME`,
`DOCKER_PASSWORD` and `GITOPS_REPO_TOKEN`. The first two may be under "Organization secrets"
instead.

Nothing runs yet. A secret does nothing until a workflow asks for it.

---

## Part F: the backend repo

Three files go into the backend repo. Two in this part, the third in Part I.

**How to add a file on the company GitHub without Git commands.** On the repo's web page,
with branch `master` selected: "Add file", "Create new file". Type the whole path into the
name box, with the slashes. Each slash makes a folder. Paste the content, press "Commit
changes", and commit directly to `master`.

**Paste the text exactly as it is.** In these files the spaces at the start of a line carry
meaning. Copy a file from the [appendix](#appendix-every-file) with the copy button of its
grey box, or from the file on this PC, and do not let an editor change the indentation.

### F1. Add the script

| | |
|---|---|
| Repo | Backend, branch `master` |
| Path to type | `deploy/ci/set_image_tag.py` |
| Content | [`deploy/ci/set_image_tag.py`](#deployciset_image_tagpy) |

**You should see:** the file on the repo's web page under `deploy/ci/`. Nothing starts.

### F2. Add the workflow `Publish`

| | |
|---|---|
| Repo | Backend, branch `master` |
| Path to type | `.github/workflows/publish.yaml` |
| Content | [`deploy/github-actions/backend/publish.yaml`](#deploygithub-actionsbackendpublishyaml) |

The name starts with a dot: `.github`.

**You should see:** on the tab "Actions", a workflow named `Publish` in the list on the left.
No run has started, because adding a file under `.github/` does not count as a code change.

If the page shows a red message about the file instead, a line lost its indentation while
pasting. Open the file with the pencil and compare it with the appendix.

### F3. The first run, with the button

1. Tab "Actions". Click `Publish` in the list on the left.
2. On the right, press `Run workflow`. A small box opens. Leave the branch on `master` and
   press the green `Run workflow` in the box.
3. After a few seconds a new line appears in the list, with a yellow circle. Click it, then
   click the box `publish`.

The job first waits for a build machine. That should take seconds. If it takes more than
ten minutes, see Check 10.

**You should see** the steps turn green one after the other:

| Step | What it does | If it turns red |
|---|---|---|
| Set up job | GitHub's own first line, once a build machine has taken the job | |
| Check the keys | Looks whether the three secrets exist | It names the missing one. Part E |
| Get the code | Downloads the commit of `master` | |
| Name the image | Makes the tag and prints it | |
| Set up the builder | Starts the build program | |
| Log in to the registry | `docker login` with the two registry keys | The keys are wrong. E1 |
| Look whether the registry has this tag already | Decides whether to build | |
| Prepare the build folder | Writes the one-line `config.yaml` and the list of things to keep out | No `Dockerfile` in the repo. Check 12 |
| Build the image | `docker build`. The longest step | See [If something goes wrong](#if-something-goes-wrong) |
| Look into the image | Reads the `config.yaml` inside and looks for the folder `tests` | The message says which of the two |
| Push the image | `docker push` | The account may not write. E1 |
| Write the tag into the stage settings | Changes the `tag:` line under `backend:` and commits it to `master` | `GITOPS_REPO_TOKEN`. E2, E3 |
| Tidy up the build machine | Removes the image and the working copy from the build machine | |

At the end the circle of the run is green. Click "Summary" at the top left of the run. Under
the heading "Stage" it shows the image and one line such as:

```
backend     2026.12.02-381ad3b -> 2026.12.08-1a2b3c4
```

Two things that are normal:

- **The four steps from "Prepare the build folder" to "Push the image" are grey**, and the
  step before them says the tag "is in the registry already". This commit was built on the
  same day before. The run then only writes the tag.
- **A yellow note at the top of the run**, for example one about "Node.js". Such notes are
  about the ready-made steps. They are not errors.

If a step is red, click it. Its last lines say why. Nothing was written to Git unless the
step "Write the tag into the stage settings" is green, so a failed run leaves stage and
production exactly as they were. After the cause is fixed, press `Re-run jobs` at the top
right of the run (on some versions `Re-run all jobs`).

### F4. Look at what the run did

1. The backend repo, tab "Code", then the link with the number of commits. The newest commit
   on `master` is `[deploy] stage backend image <tag> [skip ci]`.
2. Open `deploy/argocd/environments/stage/data-agent.yaml`. Under `backend:` the line `tag:`
   has the new tag. The button "History" on the file's page lists the commit, and a click on
   it shows that one line changed and nothing else.
3. Tab "Actions". There is no second run of `Publish`. The commit of step 1 did not start
   one.

**You should see** all three. If a second run did start, tell me before you go on.

### F5. Bring it to stage by hand, this once

Argo CD, `data-agent-stage`: `REFRESH`. The tile turns `OutOfSync`. Press `DIFF`.

**You should see** the image line of the Deployment `data-agent-backend` with the old and
the new tag.

**`DIFF` may show more than that.** It shows everything that changed on `master` since stage
was synced the last time. If that was before 2026-12-03, it includes the `nodeSelector`
lines you added for `gpu08`. This Sync then also moves all nine stage pods to `gpu08`, next
to the nine of production. The two Milvus pods together ask for 24 GiB of memory there. I
said this on 2026-12-03 as well. If you do not want it now, stop here and tell me.

Press `SYNC`, then `SYNCHRONIZE`.

**You should see:** the backend pod is replaced, and after a minute or two the tile is
`Synced` and `Healthy`. Open `https://stage.gtrai.sec.samsung.net/data-agent`, log in, and
ask one question. This is the first image that was not built on the server, so this small
test is worth doing.

---

## Part G: the other three repos

One file per repo. It goes onto the branch you wrote down in Check 9. The path to type is
the same in all three: `.github/workflows/publish.yaml`.

### G1. Frontend

| | |
|---|---|
| Repo | Frontend |
| Path to type | `.github/workflows/publish.yaml` |
| Content | [`deploy/github-actions/frontend/publish.yaml`](#deploygithub-actionsfrontendpublishyaml) |

Then start it as in F3: "Actions", `Publish`, `Run workflow`.

**You should see:** the run turns green. It has no step "Prepare the build folder", because
the frontend builds straight from its own folder. Its step "Look into the image" says
`server.js is in the image, and .env is not.` The summary shows a line that starts with
`frontend`.

In the **backend** repo there is a new commit on `master`:
`[deploy] stage frontend image <tag> [skip ci]`. The frontend's tag is written into the
backend repo because that is where the settings files are.

### G2. MongoDB MCP server

| | |
|---|---|
| Repo | MongoDB MCP server |
| Path to type | `.github/workflows/publish.yaml` |
| Content | [`deploy/github-actions/mongodb-mcp/publish.yaml`](#deploygithub-actionsmongodb-mcppublishyaml) |

Start it as in F3.

**You should see:** a green run, and in the backend repo the commit
`[deploy] stage mongodbMcp image <tag> [skip ci]`.

### G3. Milvus MCP server

| | |
|---|---|
| Repo | Milvus MCP server |
| Path to type | `.github/workflows/publish.yaml` |
| Content | [`deploy/github-actions/milvus-mcp/publish.yaml`](#deploygithub-actionsmilvus-mcppublishyaml) |

Start it as in F3.

**You should see:** a green run, and in the backend repo the commit
`[deploy] stage milvusMcp image <tag> [skip ci]`.

The code of the two MCP servers may not have changed since 2026-12-02. The run builds them
anyway, because the date in the tag is new. That is wanted here: afterwards all four images
on stage come from the build machines.

### G4. Sync stage and test it

Argo CD, `data-agent-stage`: `REFRESH`, `DIFF`, `SYNC`.

**You should see:** in `DIFF` three image lines, for the frontend and the two MCP servers.
After the Sync the three pods are replaced and the tile is `Synced` and `Healthy`.

Then run the stage test of the deploy guide, C8. All four programs on stage are now images
that GitHub built, so this test is what tells you that they are as good as the ones built by
hand. Do not go on to Part I before it passes.

---

## Part H: stage follows by itself

Until here you pressed `SYNC` on stage after every run. This part removes that click.

Do H1 while the tile `data-agent-stage` says `Synced`. If it says `OutOfSync` at that moment,
Argo CD syncs whatever is waiting as soon as you press the button.

### H1. Switch it on

1. Argo CD, open `data-agent-stage`.
2. Press `DETAILS` in the row of buttons at the top. On an older Argo CD it is `APP DETAILS`.
3. Scroll down to `SYNC POLICY` and press `ENABLE AUTO-SYNC`. Confirm.
4. Two more lines appear, `PRUNE RESOURCES` and `SELF HEAL`. Leave both off: do not press
   their buttons.

**You should see:** `SYNC POLICY` says `AUTOMATED`, and the button now says
`DISABLE AUTO-SYNC`. Nothing else changes, because stage was `Synced`.

What the two switches you left off would do:

| Switch | On would mean | Why it stays off |
|---|---|---|
| `PRUNE RESOURCES` | Argo CD deletes an object from the cluster as soon as it is gone from Git | A deletion should never happen without you looking |
| `SELF HEAL` | Argo CD undoes every change made by hand in the cluster within minutes | A change by hand, for example a restart or a test, should stay until the next commit |

### H2. Write it into the Application file

The Application lives in Argo CD because you pasted it (C2). The file in Git is only the
record of its text. Make the record say the same, with the pencil on `master`, in
`deploy/argocd/applications/data-agent-stage.yaml`. The last three lines become five:

```yaml
  syncPolicy:
    automated:
      prune: false
      selfHeal: false
    syncOptions:
      - CreateNamespace=false
```

This edit starts no build and changes nothing in the cluster.

### H3. The proof is your next push

Nothing to do now. With the next code change that you push to `master` of any of the four
repos, **you should see**, without pressing anything:

1. A run of `Publish` appears on that repo's tab "Actions" and turns green.
2. A commit by `data-agent-ci` appears on `master` of the backend repo.
3. Within about three minutes `data-agent-stage` turns `OutOfSync`, then syncs by itself,
   and the pod of that program is replaced.

Argo CD looks at Git every three minutes unless it was set up otherwise. `REFRESH` makes it
look at once.

---

## Part I: production with one button

### I1. Add the workflow `Promote to production`

| | |
|---|---|
| Repo | Backend, branch `master` |
| Path to type | `.github/workflows/promote-production.yaml` |
| Content | [`deploy/github-actions/backend/promote-production.yaml`](#deploygithub-actionsbackendpromote-productionyaml) |

**You should see:** on the tab "Actions" of the backend repo, a second workflow in the list
on the left, `Promote to production`. It never starts by itself.

### I2. Press the button

Only after the stage test of G4 has passed.

1. Backend repo, tab "Actions", `Promote to production`, `Run workflow`.
2. The box has two fields:

   | Field | Value |
   |---|---|
   | Which programs get the version that stage has | `all` |
   | Allow going back to an older version | Leave it empty |

3. Press the green `Run workflow`, wait for the green circle, and open the run's "Summary".

**You should see**, under "Production settings file", four lines such as:

```
backend     2026.12.07-f95e755 -> 2026.12.08-1a2b3c4
frontend    2026.12.07-d191b68 -> 2026.12.08-5d6e7f8
mongodbMcp  2026.12.02-eb4632d -> 2026.12.08-9a8b7c6
milvusMcp   2026.12.02-6e0f676 -> 2026.12.08-0f1e2d3
```

On the left is what production had, on the right what stage has. On `master` there is a new
commit, `[deploy] production gets the stage version of: all [skip ci]`.

Nothing has changed in the cluster. The workflow changed one file in Git and ended.

If the run is red and the summary says "Nothing was changed", read the lines below it. The
usual reason: a stage tag is older than the production tag. That program was not published
to stage yet (Part F or G), or stage was put back on purpose.

### I3. Sync production

Argo CD, `data-agent-prod`: `REFRESH`, then `DIFF`.

**You should see** four image lines and nothing else. If `DIFF` shows more, something else
changed on `master` since the last production Sync. Read it before you go on.

Choose the moment: the backend is replaced, and answers that are being written are cut for
about a minute. Then `SYNC`, `SYNCHRONIZE`.

**You should see:** the four pods are replaced, and the tile is `Synced` and `Healthy`.

### I4. Test production

Open `https://dice.gtrai.sec.samsung.net/data-agent`, log in, and ask one question that
needs MongoDB and one that needs Milvus (deploy guide, D9).

If something is wrong, go back first and look for the cause afterwards:
[Going back](#going-back).

---

## Later: everyday use

### A new version

1. Push the code to `master` of the repo of that program. If the repo's branch is `main`, to
   `main`.
2. Wait for the green circle on the repo's tab "Actions". A few minutes later stage runs it.
3. Test on stage.
4. Backend repo, "Actions", `Promote to production`, `Run workflow`. Choose the program, or
   `all`.
5. Argo CD, `data-agent-prod`: `REFRESH`, `DIFF`, `SYNC`.

Choosing `all` in step 4 is always safe: a program whose tag is the same on stage and in
production is reported as `unchanged` and its pod is not touched.

### What starts a build, and what does not

For the backend repo:

| You push to `master` | Result |
|---|---|
| Only files under `deploy/`, `docs/`, `tests/` or `.github/`, or only `.md` files | Nothing runs |
| Anything else: program code, a requirements file, the `Dockerfile` | `Publish` runs |
| Both kinds in one push | `Publish` runs |
| Anything, to another branch | Nothing runs |

For the two MCP servers the list of things that start nothing is the same without `deploy/`.
For the frontend it is `dev/`, `.github/` and `.md` files.

To build without a code change, press `Run workflow` of `Publish`. Leave its branch on
`master`: the button builds the branch you choose there, and what it builds goes to stage.

### Your own pushes to `master` of the backend repo

`master` of the backend repo now gets commits you did not make, a few minutes after each
build. Your copy of `master` is then behind. Before you push your own commits there, pull:

```bash
git pull origin master
```

If you forget, the push answers `rejected` and `fetch first`. Nothing is lost. Pull, then
push again. The commits of `data-agent-ci` touch only the two settings files, so they do not
collide with code.

The rule of the deploy guide still holds, and it matters more now: change the files under
`deploy/argocd/` on `master` only, never on a working branch.

### A changed setting

As before: change the line in the settings file on `master` with the pencil. For stage the
change now reaches the cluster by itself within a few minutes (Part H). For production
press `REFRESH` and `SYNC`.

The pencil and the workflows do not get in each other's way. A workflow always starts from
the newest state of the file and changes only its `tag:` line.

### Going back

**Production.** Put the previous tag into the production file with the pencil, then
`REFRESH` and `SYNC` on `data-agent-prod`, as in the deploy guide ("Going back to the
previous version"). To find the previous tag: open
`deploy/argocd/environments/production/data-agent.yaml` on the web page and press "History".
Each commit of `data-agent-ci` shows the tag before and after.

**Stage.** The same with the stage file. With Part H done, stage follows by itself.

The production button is not the tool for going back. It copies from stage, and it refuses
an older version unless you tick the box.

### The token ran out

On the day the token of E2 ends, the step "Write the tag into the stage settings" turns red
with `Authentication failed`. The image of that run is in the registry already. Only the tag
was not written.

1. Make a new token as in E2.
2. In each of the four repos: "Settings", "Secrets and variables", "Actions", click
   `GITOPS_REPO_TOKEN`, "Update", paste the new token.
3. Open the red run and press `Re-run jobs`. On the same day it finds the image in the
   registry, skips the build, and writes the tag. On a later day the date in the tag is a
   new one, so it builds once more and then writes the tag.

If Argo CD reads the backend repo with a token of yours as well (B3), that one has its own
date and its own place: Argo CD, "Settings", "Repositories".

### The registry key changed

Replace `DOCKER_PASSWORD` in the four repos the same way. If the organization provides the
key (Check 11), there is nothing for you to do.

### Switching the automation off

Each piece has its own switch, and none of them deletes anything.

| To stop | Do |
|---|---|
| Builds on a push, in one repo | Tab "Actions", click `Publish`, the `...` button at the top right, "Disable workflow" |
| Stage syncing by itself | Argo CD, `data-agent-stage`, `DETAILS`, `DISABLE AUTO-SYNC` |
| Everything | Both of the above. Part A of the deploy guide and the pencil work as before |

### A fifth program

If the data agent ever gets another program with its own image: its block in the two
settings files needs a `tag:` line, the list `PROGRAMS` at the top of
`deploy/ci/set_image_tag.py` needs its name, the list `options:` in
`promote-production.yaml` needs it too, and its repo gets a copy of a `publish.yaml` with
its own names in the block `env:`.

---

## If something goes wrong

Where to look first: the run's page. Click the red step. Its last lines are the reason.

| What you see | What it means | What to do |
|---|---|---|
| No tab "Actions" in a repo | Actions is switched off for it | Check 9 |
| No button `Run workflow` | The workflow file is not on the repo's main branch, or you clicked "All workflows" and not the workflow's name | Click `Publish` in the left list. If there is no such name, the file is not at `.github/workflows/publish.yaml` on that branch |
| The page of the workflow shows a red message about line and column | The file is not valid any more. A line lost its indentation while pasting | Compare with the appendix. The spaces at the start of each line have to be the same |
| The run stays yellow: "Waiting for a runner to pick up this job" | No build machine with the labels `code-linux` and `code-xlarge` is allowed to work for this repo, or all are busy | Wait ten minutes. Then Check 10 |
| The job is grey, "skipped" | The repo is on `github.com`, not on the company GitHub. The workflow leaves the job out there on purpose | Nothing. If this happens on the company GitHub, tell me |
| Red before any step: "Unable to resolve action", and it names `code-actions/...` or `actions/checkout` | This repo may not use that ready-made step | "Settings", "Actions", "General": choose "Allow all actions and reusable workflows", or have the named one allowed |
| "Check the keys": `The secret ... is missing` | No secret with exactly that name in this repo | Part E. The name is in capital letters |
| "Log in to the registry": `unauthorized` or `incorrect username or password` | `DOCKER_USERNAME` or `DOCKER_PASSWORD` holds something else than what worked in `docker login` | Store both again (E1). Watch for a space at the end |
| "Prepare the build folder": `no Dockerfile in its top folder` | The repo has no `Dockerfile` | Check 12 |
| "Build the image": a line with `pip`, and `CERTIFICATE_VERIFY_FAILED`, `SSLError` or `timed out` | From the build machine, `pip` does not reach the store of Python packages the way it does from the server | Send me these lines. The defect agent's `Dockerfile` solves the same thing with three lines and a folder of certificates, and the data agent's can copy that |
| "Build the image" of the frontend: `npm ci` fails with a network or certificate error | The same, for the store of JavaScript packages | Send me the lines |
| "Build the image" of the frontend: `Module not found: Can't resolve ...` | A file the program needs is in the folder on the server but was never committed | Check 12, the row about the frontend folder. Commit and push the file |
| "Build the image": `pull access denied` or `not found`, for an image whose name starts with `docker-remote.bart.sec.samsung.net/` | The build machine cannot download the base image | Send me the line |
| "Look into the image": `Unable to find image` | The build step did not hand the image over to Docker on the build machine | Send me the lines of the build step. The files then switch to the defect agent's order: push first, look afterwards |
| "Look into the image": `The config.yaml inside the image is not the one-line file` | The image would hold a settings file with keys. It was not pushed | Tell me. Do not build by another way meanwhile |
| "Look into the image": `The folder tests is inside the image` | The list of things to keep out was not used. The image was not pushed | Send me the lines of the build step |
| "Look into the image" of the frontend: `The file .env is inside the image` | The frontend repo has no `.dockerignore`, or `.env` is not on it | Check 12, the row about `.dockerignore` |
| "Push the image": `denied` or `unauthorized` | The account may log in but not write | Use the account that pushed on 2026-12-02 (E1) |
| "Write the tag": `Authentication failed`, `could not read Username`, or `403` | `GITOPS_REPO_TOKEN` is wrong, has ended, or its owner may not write into the backend repo | [The token ran out](#the-token-ran-out) |
| "Write the tag": `Remote branch master not found` | The backend repo has no branch `master` | Tell me the branch name. It is one line, `DEPLOY_BRANCH`, in each of the five workflow files |
| "Write the tag": `deploy/ci/set_image_tag.py is not on branch master` | F1 was not done, or the file is at another path | F1 |
| "Write the tag": `there is no block 'backend:'` or `has no line 'tag:'` | The settings file was changed so that the script does not find the line. A block has to start at the very left, and its `tag:` line has to be indented | Compare the file with the one in the appendix of the deploy guide |
| "Write the tag": `protected branch` or `push declined` | `master` of the backend repo has a rule that refuses this push | Tell me the full message |
| "Write the tag": `python3: command not found` | The build machine has no Python | Tell me. The script can be replaced by two lines of shell |
| A run of `Publish` starts in the backend repo right after a commit of `data-agent-ci` | The protection against the circle is gone: the line `'deploy/**'` is missing in the workflow file | Disable the workflow at once ("Actions", `Publish`, `...`, "Disable workflow"), then put the line back |
| You pushed code, and no run appears | The push went to another branch, or it changed only files that start nothing, or the workflow is disabled | [What starts a build](#what-starts-a-build-and-what-does-not) |
| The run is green, but stage still runs the old version | Argo CD has not looked yet, or Part H is not done | `REFRESH` on `data-agent-stage`. If it then says `OutOfSync` and stays so, press `SYNC` once |
| `data-agent-stage` stays `OutOfSync` although auto-sync is on | The last Sync of this commit failed. Argo CD does not try the same commit twice | Open the tile and read the red line. After the cause is fixed, press `SYNC` once |
| A stage pod: `ImagePullBackOff` after a green run | The cluster cannot download the image that was just pushed | Compare the tag in the stage file with the tag in the run's summary. If they are equal, send me the line from `EVENTS` |
| `Promote to production`: "Nothing was changed", and a line with "which is older than" | Stage has an older version of that program than production | Publish that program to stage first. Only if you really want the older one: run again with the box ticked |
| `Promote to production`: every line says `unchanged` | Production has these tags already | Nothing |
| Your `git push` to `master` answers `rejected` and `fetch first` | `data-agent-ci` committed after your last pull | `git pull origin master`, then push again |
| A merge into `master` complains about a file under `deploy/argocd/environments/` | The file was changed on the working branch too | Keep the version of `master` |

---

## What I could not check from here

This PC has no access to the company GitHub, the build machines, the registry or the
cluster. No workflow of this guide has run anywhere. These points are conclusions from the
files you gave me.

1. **That your four repos may use the build machines** with the labels `code-linux` and
   `code-xlarge`. I know only that the defect agent's repos do. Check 10 and F3.
2. **That the four ready-made steps are allowed in your repos.** Same source, same doubt.
3. **That the build machines reach the stores of Python and JavaScript packages.** The
   server does, since you built there. The defect agent's `Dockerfile` carries the company's
   certificates for this, and the data agent's has nothing like it. If a build fails, this
   is the first place I would look. The row is in
   [If something goes wrong](#if-something-goes-wrong).
4. **One setting I added to a ready-made step.** The defect agent lets the build step push
   the image directly. Here the build step keeps the image on the build machine (`load`),
   so that it can be looked into first, and a plain `docker push` follows. Both are normal
   uses of that step, and the defect agent's production workflow runs `docker run` and
   `docker push` on the same machines. This exact combination has not run there.
5. **What the repos of the frontend and the two MCP servers are called on the company
   GitHub, who owns them, and what their branch is called.** The files do not need the first
   two. For the branch they accept `master` and `main`.
6. **Whether the `Dockerfile` of each Python program is committed in the company repo.** On
   this PC it is. On the server A2 to A4 took it from beside the code folder. Check 12.
7. **Whether everything the frontend needs is committed.** Check 12.
8. **The names of buttons and menus** on your GitHub and your Argo CD. They differ a little
   between versions. I wrote the ones I know and the older name where I know one.
9. **That `[skip ci]` is understood by your GitHub.** It is the second of two protections
   (Decisions, point 6). The first one does not depend on it.
10. **That nothing refuses a commit pushed with your token under the name `data-agent-ci`.**
    The defect agent does the same with `defect-studio-ci`.
11. **How often your Argo CD looks at Git.** Three minutes is the usual setting.
12. **The folder `deploy/argocd/` on this PC is not what the company repo has.** Yours has the
    `nodeSelector` lines and newer production tags. This guide changes nothing in that
    folder, and the workflows read the company's files, so it does not matter here. I did
    not bring this PC's copy up to date.

What I did check on this PC:

- All five workflow files are valid YAML. Every block of shell commands in them passes the
  shell's own syntax check. Every reference from one step to another points at a step that
  exists.
- The script, against copies of both settings files, with comments and without, with Linux
  and with Windows line endings. It changes the one `tag:` line and nothing else.
- The step "Write the tag into the stage settings" and the whole step of
  `Promote to production`, with their exact text from the files, against a throwaway Git
  repo on this PC in place of the company address:
  - the normal case: one commit, one changed line;
  - the same tag a second time: no commit;
  - somebody else pushes in between: the step starts again and both changes are kept;
  - `Promote to production` with today's tags (stage on 2026-12-02, production on
    2026-12-07): it refuses, names both programs and changes nothing;
  - a missing token, and a missing script: the step stops with the message from the table.

---

## What is still open after this

1. **The token is personal, ends on a date, and can do more than it needs.** It writes a tag
   into one repo, but it may change every repo you can change, and everyone who may change
   a workflow in one of the four repos could misuse it. The lasting answer is a token of a
   shared team account that may write into the backend repo only. The same holds for the
   token Argo CD may be reading with (deploy guide, What is still open, item 3).
2. **No tests before the build** (Decisions, point 12). The first step would be to repair
   the one failing backend test, the second a `pytest` step before "Build the image".
3. **Production still needs your click in Argo CD.** It can be made automatic the way the
   defect agent does it. That needs a key for Argo CD stored in the backend repo and a
   longer workflow. I would add it only when the click is a burden.
4. **Old images stay in the registry.** Every build adds one. The DICE repo has a workflow
   that cleans its own (`jfrog-docker-cleanup.yml`). Nothing cleans the data agent's.
5. **Nobody is told when a run fails,** except by the mail GitHub sends to the person who
   pushed. A red run of `Publish` means stage did not change, so nothing breaks, but the new
   version is not there either.
6. **Stage and production still share MongoDB, the bucket and the language model** (deploy
   guide, "What stage shares with production"). A version that stage now gets by itself can
   therefore still write into real data.
7. **The two Applications are not in Git as live objects.** Unchanged from the deploy guide
   (item 4 there). After H1 the stage Application in Argo CD differs from the record in Git
   until H2 is done.
8. **The folders and containers on `10.240.35.180`** are not needed for building any more.
   Whether to keep the code folders there is yours to decide. Part A still works as long as
   they exist.

---

## Appendix: every file

The same six files are in this repo, in `deploy/ci/` and `deploy/github-actions/`. The table
in [All names in one place](#all-names-in-one-place) says where each one goes.

The three `publish.yaml` files of the Python programs are the same except for the comment at
the top, the branch list, the line `'deploy/**'` with its comment, and a few lines with
names: the group under `concurrency:`, the block `env:`, and the name of the builder.

### `deploy/ci/set_image_tag.py`

Goes into the backend repo, branch `master`, under the same path (F1).

````python
# Writes image tags into the data agent's settings files
# (deploy/argocd/environments/<environment>/data-agent.yaml).
#
# Used by the GitHub Actions workflows "Publish" (in each of the four repos)
# and "Promote to production" (in the backend repo). They run the copy of
# this file that is on branch master of the backend repo.
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
#   python3 set_image_tag.py show    <file>
#   python3 set_image_tag.py set     <file> <program> <tag>
#   python3 set_image_tag.py promote <stage file> <production file> <programs> [--allow-older]
#
# <program> is the name of a block in the file: backend, frontend, mongodbMcp
# or milvusMcp. <programs> is "all", or several of them with commas between.
#
# Only the  tag: "..."  line of a block is changed. Every other line, and
# every comment, stays as it is. Needs nothing but Python 3.6 or newer.

import io
import re
import sys

PROGRAMS = ["backend", "frontend", "mongodbMcp", "milvusMcp"]

TAG_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$")
DATED_TAG_PATTERN = re.compile(r"^(\d{4}\.\d{2}\.\d{2})-")
TAG_LINE_PATTERN = re.compile(r"""^(\s+)tag:[ \t]*(?:"([^"]*)"|'([^']*)'|([^\s#]*))(.*)$""")


class TagError(Exception):
    pass


def read_lines(path):
    # newline="" keeps the line endings of the file exactly as they are.
    with io.open(path, "r", encoding="utf-8", newline="") as file:
        return file.read().splitlines(True)


def write_lines(path, lines):
    with io.open(path, "w", encoding="utf-8", newline="") as file:
        file.write("".join(lines))


def find_tag_line(lines, program, path):
    """Returns the index of the tag line directly below `<program>:`."""
    start = None
    for index, line in enumerate(lines):
        if re.match(r"^" + re.escape(program) + r":\s*(#.*)?$", line.rstrip("\r\n")):
            start = index
            break
    if start is None:
        raise TagError(f"{path}: there is no block '{program}:'")

    child_indent = None
    for index in range(start + 1, len(lines)):
        text = lines[index].rstrip("\r\n")
        if not text.strip() or text.lstrip().startswith("#"):
            continue
        if not text.startswith((" ", "\t")):
            break  # the next block starts here
        indent = len(text) - len(text.lstrip())
        if child_indent is None:
            child_indent = indent
        if indent == child_indent and TAG_LINE_PATTERN.match(text):
            return index
    raise TagError(f"{path}: the block '{program}:' has no line 'tag:'")


def get_tag(lines, program, path):
    match = TAG_LINE_PATTERN.match(lines[find_tag_line(lines, program, path)].rstrip("\r\n"))
    return next((group for group in match.groups()[1:4] if group is not None), "")


def set_tag(lines, program, tag, path):
    """Changes the tag of one program. Returns the tag that was there before."""
    if not TAG_PATTERN.match(tag):
        raise TagError(f"'{tag}' is not a valid image tag")
    index = find_tag_line(lines, program, path)
    text = lines[index].rstrip("\r\n")
    ending = lines[index][len(text):]
    match = TAG_LINE_PATTERN.match(text)
    old_tag = next((group for group in match.groups()[1:4] if group is not None), "")
    lines[index] = f'{match.group(1)}tag: "{tag}"{match.group(5)}{ending}'
    return old_tag


def is_older(tag, other_tag):
    """True when both tags start with a date and the date of `tag` is the earlier one."""
    date = DATED_TAG_PATTERN.match(tag)
    other_date = DATED_TAG_PATTERN.match(other_tag)
    if not date or not other_date:
        return False
    return date.group(1) < other_date.group(1)


def parse_programs(text):
    if text.strip() == "all":
        return list(PROGRAMS)
    programs = [name.strip() for name in text.split(",") if name.strip()]
    unknown = [name for name in programs if name not in PROGRAMS]
    if unknown or not programs:
        raise TagError(f"'{text}' is not 'all' and not a list of: {', '.join(PROGRAMS)}")
    return programs


def show(path):
    lines = read_lines(path)
    for program in PROGRAMS:
        print(f"{program:<11} {get_tag(lines, program, path) or '(empty)'}")


def set_one(path, program, tag):
    if program not in PROGRAMS:
        raise TagError(f"'{program}' is not one of: {', '.join(PROGRAMS)}")
    lines = read_lines(path)
    old_tag = set_tag(lines, program, tag, path)
    if old_tag == tag:
        print(f"{program:<11} already {tag}")
        return
    write_lines(path, lines)
    print(f"{program:<11} {old_tag or '(empty)'} -> {tag}")


def promote(stage_path, production_path, programs_text, allow_older):
    programs = parse_programs(programs_text)
    stage_lines = read_lines(stage_path)
    production_lines = read_lines(production_path)

    # Look at everything first, so that either all programs change or none.
    changes = []
    problems = []
    for program in programs:
        stage_tag = get_tag(stage_lines, program, stage_path)
        production_tag = get_tag(production_lines, program, production_path)
        if not stage_tag:
            problems.append(f"{program}: stage has no tag")
        elif is_older(stage_tag, production_tag) and not allow_older:
            problems.append(
                f"{program}: stage has {stage_tag}, which is older than production's {production_tag}"
            )
        changes.append((program, production_tag, stage_tag))
    if problems:
        raise TagError(
            "Nothing was changed.\n  " + "\n  ".join(problems)
            + "\nPublish the program to stage first, or tick 'Allow going back to an older version'."
        )

    for program, production_tag, stage_tag in changes:
        if production_tag == stage_tag:
            print(f"{program:<11} unchanged ({stage_tag})")
            continue
        set_tag(production_lines, program, stage_tag, production_path)
        print(f"{program:<11} {production_tag or '(empty)'} -> {stage_tag}")
    write_lines(production_path, production_lines)


def main(arguments):
    try:
        if len(arguments) == 2 and arguments[0] == "show":
            show(arguments[1])
        elif len(arguments) == 4 and arguments[0] == "set":
            set_one(arguments[1], arguments[2], arguments[3])
        elif len(arguments) in (4, 5) and arguments[0] == "promote":
            if len(arguments) == 5 and arguments[4] != "--allow-older":
                raise TagError(f"unknown option '{arguments[4]}'")
            promote(arguments[1], arguments[2], arguments[3], len(arguments) == 5)
        else:
            raise TagError(
                "usage: set_image_tag.py show <file> | set <file> <program> <tag> | "
                "promote <stage file> <production file> <programs> [--allow-older]"
            )
    except (TagError, IOError) as error:
        print(f"set_image_tag.py: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
````

### `deploy/github-actions/backend/publish.yaml`

Goes into the backend repo, branch `master`, as `.github/workflows/publish.yaml` (F2).

````yaml
# Publish: builds the backend image, pushes it to the registry, and writes
# the new tag into the stage settings file of the data agent.
#
# This file belongs into the backend repo on the company GitHub, as
#   .github/workflows/publish.yaml
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
# It starts by itself when code is pushed to branch master, and by hand with
# the button "Run workflow" on the repo's "Actions" page.

name: Publish

on:
  push:
    branches:
      - master
    # A push that changes only these files does not start a build.
    # 'deploy/**' has to stay in this list: the last step of this workflow
    # writes into deploy/, and without this line it would start itself again.
    paths-ignore:
      - 'deploy/**'
      - 'docs/**'
      - 'tests/**'
      - '.github/**'
      - '**.md'
  workflow_dispatch:

permissions:
  contents: read

# Two runs of this workflow never work at the same time. The second one waits.
concurrency:
  group: data-agent-publish-backend
  cancel-in-progress: false

env:
  REGISTRY: dice-docker-local.bart.sec.samsung.net
  IMAGE: dice-docker-local.bart.sec.samsung.net/cosmo-data-agent-backend
  # The folder name the Dockerfile expects (COPY ./cosmo-data-agent-backend ...).
  CODE_DIR: cosmo-data-agent-backend
  # The one line of the config.yaml inside the image.
  SERVER_PORT: "18080"
  # The block of the settings file that gets the tag.
  PROGRAM: backend
  # Where the settings files are: the backend repo, branch master.
  DEPLOY_REPO: GT8-AutomationVision/cosmo-data-agent-backend
  DEPLOY_BRANCH: master
  VALUES_FILE: deploy/argocd/environments/stage/data-agent.yaml

jobs:
  publish:
    # Only on the company GitHub. A copy of this repo on github.com has no
    # build machines, so there the job is skipped.
    if: github.server_url != 'https://github.com'
    # The build machines of the company, the same ones the defect agent uses.
    runs-on: [code-linux, code-xlarge]
    timeout-minutes: 45
    steps:
      - name: Check the keys
        env:
          DOCKER_USERNAME: ${{ secrets.DOCKER_USERNAME }}
          DOCKER_PASSWORD: ${{ secrets.DOCKER_PASSWORD }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          missing=0
          for key in DOCKER_USERNAME DOCKER_PASSWORD GITOPS_REPO_TOKEN; do
            if [ -z "${!key}" ]; then
              echo "::error::The secret $key is missing in this repo (guide, Part E)"
              missing=1
            fi
          done
          exit "$missing"

      - name: Get the code
        uses: actions/checkout@v4
        with:
          path: ${{ env.CODE_DIR }}

      - name: Name the image
        id: tag
        run: |
          set -euo pipefail
          # The date in Korea, then the commit. The same form as the tags made by hand.
          TAG="$(TZ=Asia/Seoul date +%Y.%m.%d)-$(git -C "$CODE_DIR" rev-parse --short=7 HEAD)"
          echo "tag=$TAG" >> "$GITHUB_OUTPUT"
          echo "Image: $IMAGE:$TAG"

      - name: Set up the builder
        uses: code-actions/docker-setup-buildx-action@v3
        with:
          name: data-agent-backend-${{ github.run_id }}
          driver: docker-container
          use: true

      - name: Log in to the registry
        uses: code-actions/docker-login-action@v1
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      # A tag is never used for other content. If this commit was built today
      # already, the image in the registry is kept and only the tag is written.
      - name: Look whether the registry has this tag already
        id: registry
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          if docker buildx imagetools inspect "$IMAGE:$TAG" > /dev/null 2>&1; then
            echo "found=true" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is in the registry already. It is not built again."
          else
            echo "found=false" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is not in the registry yet. It is built now."
          fi

      # The same build folder as in Part A of the deploy guide: the code in a
      # folder of its own, a config.yaml of one line beside it, and a list of
      # things that stay out of the image.
      - name: Prepare the build folder
        if: steps.registry.outputs.found != 'true'
        run: |
          set -euo pipefail
          if [ ! -f "$CODE_DIR/Dockerfile" ]; then
            echo "::error::This repo has no Dockerfile in its top folder (guide, Check 12)"
            exit 1
          fi
          echo "server_port: $SERVER_PORT" > config.yaml
          cat > .dockerignore <<'EOF'
          **/.git
          **/.github
          **/__pycache__
          **/logs
          **/tests
          **/docs
          */temp
          */deploy
          */config.yaml
          */DEPLOY*
          */ARGOCD*
          */defect-studio-backend-service
          */defect-studio-train-service
          */mvp-vision-ai-platform
          */argocd-application-repository
          EOF

      - name: Build the image
        if: steps.registry.outputs.found != 'true'
        uses: code-actions/docker-build-push-action@v5
        with:
          context: .
          file: ${{ env.CODE_DIR }}/Dockerfile
          # Keep the image on the build machine for now. It is pushed two steps later.
          load: true
          push: false
          tags: ${{ env.IMAGE }}:${{ steps.tag.outputs.tag }}

      # Before the image leaves the build machine: it must hold the one-line
      # config.yaml and nothing from the exclude list. The content of the file
      # is never printed, in case it is the wrong one.
      - name: Look into the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          inside="$(docker run --rm "$IMAGE:$TAG" cat config.yaml)"
          if [ "$inside" != "server_port: $SERVER_PORT" ]; then
            echo "::error::The config.yaml inside the image is not the one-line file. The image is not pushed."
            exit 1
          fi
          if docker run --rm "$IMAGE:$TAG" test -e tests; then
            echo "::error::The folder tests is inside the image, so the exclude list was not used. The image is not pushed."
            exit 1
          fi
          echo "config.yaml has its one line, and the exclude list was used."

      - name: Push the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          docker push "$IMAGE:$TAG"

      - name: Write the tag into the stage settings
        env:
          TAG: ${{ steps.tag.outputs.tag }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          work="$RUNNER_TEMP/deploy-repo"
          rm -rf "$work"
          git clone --quiet --branch "$DEPLOY_BRANCH" \
            "https://x-access-token:${GITOPS_REPO_TOKEN}@github.sec.samsung.net/${DEPLOY_REPO}.git" "$work"
          cd "$work"
          if [ ! -f deploy/ci/set_image_tag.py ]; then
            echo "::error::deploy/ci/set_image_tag.py is not on branch $DEPLOY_BRANCH of $DEPLOY_REPO (guide, F1)"
            exit 1
          fi
          git config user.name "data-agent-ci"
          git config user.email "data-agent-ci@noreply.sec.samsung.net"
          # Another workflow may write into the same file at the same moment.
          # Then the push is refused, and this loop starts again from the newest state.
          for attempt in 1 2 3 4 5; do
            git fetch --quiet origin "$DEPLOY_BRANCH"
            git reset --quiet --hard "origin/$DEPLOY_BRANCH"
            python3 deploy/ci/set_image_tag.py set "$VALUES_FILE" "$PROGRAM" "$TAG" | tee "$RUNNER_TEMP/change.txt"
            if git diff --quiet; then
              echo "The settings file has this tag already. Nothing to commit."
              break
            fi
            # "[skip ci]" tells GitHub not to start any workflow for this commit.
            git commit --quiet --all --message "[deploy] stage $PROGRAM image $TAG [skip ci]"
            if git push --quiet origin "HEAD:$DEPLOY_BRANCH"; then
              echo "Committed to $DEPLOY_BRANCH: $(git rev-parse --short=7 HEAD)"
              break
            fi
            if [ "$attempt" = 5 ]; then
              echo "::error::Could not push to $DEPLOY_BRANCH of $DEPLOY_REPO after 5 tries"
              exit 1
            fi
            sleep 3
          done
          {
            echo "### Stage"
            echo
            echo "Image: \`$IMAGE:$TAG\`"
            echo
            echo '```'
            cat "$RUNNER_TEMP/change.txt"
            echo '```'
          } >> "$GITHUB_STEP_SUMMARY"

      - name: Tidy up the build machine
        if: always()
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          rm -rf "$RUNNER_TEMP/deploy-repo"
          if [ -n "$TAG" ]; then
            docker rmi "$IMAGE:$TAG" > /dev/null 2>&1 || true
          fi
````

### `deploy/github-actions/backend/promote-production.yaml`

Goes into the backend repo, branch `master`, as `.github/workflows/promote-production.yaml` (I1).

````yaml
# Promote to production: copies image tags from the stage settings file into
# the production settings file of the data agent.
#
# This file belongs into the backend repo on the company GitHub, as
#   .github/workflows/promote-production.yaml
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
# It never starts by itself. It has a button: "Actions", "Promote to
# production", "Run workflow". It changes one file in Git and nothing in the
# cluster. Production changes when you press SYNC on data-agent-prod in
# Argo CD afterwards.

name: Promote to production
run-name: Promote to production (${{ inputs.programs }})

on:
  workflow_dispatch:
    inputs:
      programs:
        description: 'Which programs get the version that stage has'
        required: true
        default: all
        type: choice
        options:
          - all
          - backend
          - frontend
          - mongodbMcp
          - milvusMcp
      allow_older:
        description: 'Allow going back to an older version'
        required: false
        default: false
        type: boolean

permissions:
  contents: read

concurrency:
  group: data-agent-promote-production
  cancel-in-progress: false

env:
  # Where the settings files are: the backend repo, branch master.
  DEPLOY_REPO: GT8-AutomationVision/cosmo-data-agent-backend
  DEPLOY_BRANCH: master
  STAGE_FILE: deploy/argocd/environments/stage/data-agent.yaml
  PRODUCTION_FILE: deploy/argocd/environments/production/data-agent.yaml

jobs:
  promote:
    # Only on the company GitHub. A copy of this repo on github.com has no
    # build machines, so there the job is skipped.
    if: github.server_url != 'https://github.com'
    # The build machines of the company, the same ones the defect agent uses.
    runs-on: [code-linux, code-xlarge]
    timeout-minutes: 10
    steps:
      - name: Copy the tags from stage to production
        env:
          PROGRAMS: ${{ inputs.programs }}
          ALLOW_OLDER: ${{ inputs.allow_older }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          if [ -z "$GITOPS_REPO_TOKEN" ]; then
            echo "::error::The secret GITOPS_REPO_TOKEN is missing in this repo (guide, Part E)"
            exit 1
          fi
          option=""
          if [ "$ALLOW_OLDER" = "true" ]; then
            option="--allow-older"
          fi
          work="$RUNNER_TEMP/deploy-repo"
          rm -rf "$work"
          git clone --quiet --branch "$DEPLOY_BRANCH" \
            "https://x-access-token:${GITOPS_REPO_TOKEN}@github.sec.samsung.net/${DEPLOY_REPO}.git" "$work"
          cd "$work"
          if [ ! -f deploy/ci/set_image_tag.py ]; then
            echo "::error::deploy/ci/set_image_tag.py is not on branch $DEPLOY_BRANCH of $DEPLOY_REPO (guide, F1)"
            exit 1
          fi
          git config user.name "data-agent-ci"
          git config user.email "data-agent-ci@noreply.sec.samsung.net"
          # A Publish workflow may write into the stage file at the same moment.
          # Then the push is refused, and this loop starts again from the newest state.
          for attempt in 1 2 3 4 5; do
            git fetch --quiet origin "$DEPLOY_BRANCH"
            git reset --quiet --hard "origin/$DEPLOY_BRANCH"
            if ! python3 deploy/ci/set_image_tag.py promote "$STAGE_FILE" "$PRODUCTION_FILE" "$PROGRAMS" $option \
              > "$RUNNER_TEMP/change.txt" 2> "$RUNNER_TEMP/problem.txt"; then
              # The script refused, for example because stage has an older version.
              cat "$RUNNER_TEMP/problem.txt"
              {
                echo "### Nothing was changed"
                echo
                echo '```'
                cat "$RUNNER_TEMP/problem.txt"
                echo '```'
              } >> "$GITHUB_STEP_SUMMARY"
              echo "::error::Nothing was changed. The reason is in the lines above and on the summary page."
              exit 1
            fi
            cat "$RUNNER_TEMP/change.txt"
            if git diff --quiet; then
              echo "Production has these tags already. Nothing to commit."
              break
            fi
            # "[skip ci]" tells GitHub not to start any workflow for this commit.
            git commit --quiet --all --message "[deploy] production gets the stage version of: $PROGRAMS [skip ci]"
            if git push --quiet origin "HEAD:$DEPLOY_BRANCH"; then
              echo "Committed to $DEPLOY_BRANCH: $(git rev-parse --short=7 HEAD)"
              break
            fi
            if [ "$attempt" = 5 ]; then
              echo "::error::Could not push to $DEPLOY_BRANCH of $DEPLOY_REPO after 5 tries"
              exit 1
            fi
            sleep 3
          done
          {
            echo "### Production settings file"
            echo
            echo '```'
            cat "$RUNNER_TEMP/change.txt"
            echo '```'
            echo
            echo "Nothing has changed in the cluster yet. Next: Argo CD, data-agent-prod, REFRESH, DIFF, SYNC."
          } >> "$GITHUB_STEP_SUMMARY"

      - name: Tidy up the build machine
        if: always()
        run: rm -rf "$RUNNER_TEMP/deploy-repo"
````

### `deploy/github-actions/frontend/publish.yaml`

Goes into the frontend repo as `.github/workflows/publish.yaml` (G1).

````yaml
# Publish: builds the frontend image, pushes it to the registry, and writes
# the new tag into the stage settings file of the data agent.
#
# This file belongs into the frontend repo on the company GitHub, as
#   .github/workflows/publish.yaml
# Guide: docs/data-agent-github-actions-2026-12-07.md (in the backend repo)
#
# It starts by itself when code is pushed to branch master (or main, if that
# is what this repo calls its branch), and by hand with the button
# "Run workflow" on the repo's "Actions" page.

name: Publish

on:
  push:
    branches:
      - master
      - main
    # A push that changes only these files does not start a build.
    paths-ignore:
      - 'dev/**'
      - '.github/**'
      - '**.md'
  workflow_dispatch:

permissions:
  contents: read

# Two runs of this workflow never work at the same time. The second one waits.
concurrency:
  group: data-agent-publish-frontend
  cancel-in-progress: false

env:
  REGISTRY: dice-docker-local.bart.sec.samsung.net
  IMAGE: dice-docker-local.bart.sec.samsung.net/cosmo-data-agent-frontend
  # The block of the settings file that gets the tag.
  PROGRAM: frontend
  # Where the settings files are: the backend repo, branch master.
  DEPLOY_REPO: GT8-AutomationVision/cosmo-data-agent-backend
  DEPLOY_BRANCH: master
  VALUES_FILE: deploy/argocd/environments/stage/data-agent.yaml

jobs:
  publish:
    # Only on the company GitHub. A copy of this repo on github.com has no
    # build machines, so there the job is skipped.
    if: github.server_url != 'https://github.com'
    # The build machines of the company, the same ones the defect agent uses.
    runs-on: [code-linux, code-xlarge]
    timeout-minutes: 45
    steps:
      - name: Check the keys
        env:
          DOCKER_USERNAME: ${{ secrets.DOCKER_USERNAME }}
          DOCKER_PASSWORD: ${{ secrets.DOCKER_PASSWORD }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          missing=0
          for key in DOCKER_USERNAME DOCKER_PASSWORD GITOPS_REPO_TOKEN; do
            if [ -z "${!key}" ]; then
              echo "::error::The secret $key is missing in this repo (guide, Part E)"
              missing=1
            fi
          done
          exit "$missing"

      - name: Get the code
        uses: actions/checkout@v4

      - name: Name the image
        id: tag
        run: |
          set -euo pipefail
          for needed in Dockerfile .dockerignore; do
            if [ ! -f "$needed" ]; then
              echo "::error::This repo has no $needed in its top folder (guide, Check 12)"
              exit 1
            fi
          done
          # The date in Korea, then the commit. The same form as the tags made by hand.
          TAG="$(TZ=Asia/Seoul date +%Y.%m.%d)-$(git rev-parse --short=7 HEAD)"
          echo "tag=$TAG" >> "$GITHUB_OUTPUT"
          echo "Image: $IMAGE:$TAG"

      - name: Set up the builder
        uses: code-actions/docker-setup-buildx-action@v3
        with:
          name: data-agent-frontend-${{ github.run_id }}
          driver: docker-container
          use: true

      - name: Log in to the registry
        uses: code-actions/docker-login-action@v1
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      # A tag is never used for other content. If this commit was built today
      # already, the image in the registry is kept and only the tag is written.
      - name: Look whether the registry has this tag already
        id: registry
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          if docker buildx imagetools inspect "$IMAGE:$TAG" > /dev/null 2>&1; then
            echo "found=true" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is in the registry already. It is not built again."
          else
            echo "found=false" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is not in the registry yet. It is built now."
          fi

      # A plain build, without build arguments: it is made for the path
      # /data-agent, which stage and production both use.
      - name: Build the image
        if: steps.registry.outputs.found != 'true'
        uses: code-actions/docker-build-push-action@v5
        with:
          context: .
          # Keep the image on the build machine for now. It is pushed two steps later.
          load: true
          push: false
          tags: ${{ env.IMAGE }}:${{ steps.tag.outputs.tag }}

      # Before the image leaves the build machine: the program must be in it,
      # and the local settings file .env must not.
      - name: Look into the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          files="$(docker run --rm "$IMAGE:$TAG" ls -a)"
          if ! grep -qxF 'server.js' <<< "$files"; then
            echo "::error::There is no server.js inside the image. The image is not pushed."
            exit 1
          fi
          if grep -qxF '.env' <<< "$files"; then
            echo "::error::The file .env is inside the image. The image is not pushed."
            exit 1
          fi
          echo "server.js is in the image, and .env is not."

      - name: Push the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          docker push "$IMAGE:$TAG"

      - name: Write the tag into the stage settings
        env:
          TAG: ${{ steps.tag.outputs.tag }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          work="$RUNNER_TEMP/deploy-repo"
          rm -rf "$work"
          git clone --quiet --branch "$DEPLOY_BRANCH" \
            "https://x-access-token:${GITOPS_REPO_TOKEN}@github.sec.samsung.net/${DEPLOY_REPO}.git" "$work"
          cd "$work"
          if [ ! -f deploy/ci/set_image_tag.py ]; then
            echo "::error::deploy/ci/set_image_tag.py is not on branch $DEPLOY_BRANCH of $DEPLOY_REPO (guide, F1)"
            exit 1
          fi
          git config user.name "data-agent-ci"
          git config user.email "data-agent-ci@noreply.sec.samsung.net"
          # Another workflow may write into the same file at the same moment.
          # Then the push is refused, and this loop starts again from the newest state.
          for attempt in 1 2 3 4 5; do
            git fetch --quiet origin "$DEPLOY_BRANCH"
            git reset --quiet --hard "origin/$DEPLOY_BRANCH"
            python3 deploy/ci/set_image_tag.py set "$VALUES_FILE" "$PROGRAM" "$TAG" | tee "$RUNNER_TEMP/change.txt"
            if git diff --quiet; then
              echo "The settings file has this tag already. Nothing to commit."
              break
            fi
            # "[skip ci]" tells GitHub not to start any workflow for this commit.
            git commit --quiet --all --message "[deploy] stage $PROGRAM image $TAG [skip ci]"
            if git push --quiet origin "HEAD:$DEPLOY_BRANCH"; then
              echo "Committed to $DEPLOY_BRANCH: $(git rev-parse --short=7 HEAD)"
              break
            fi
            if [ "$attempt" = 5 ]; then
              echo "::error::Could not push to $DEPLOY_BRANCH of $DEPLOY_REPO after 5 tries"
              exit 1
            fi
            sleep 3
          done
          {
            echo "### Stage"
            echo
            echo "Image: \`$IMAGE:$TAG\`"
            echo
            echo '```'
            cat "$RUNNER_TEMP/change.txt"
            echo '```'
          } >> "$GITHUB_STEP_SUMMARY"

      - name: Tidy up the build machine
        if: always()
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          rm -rf "$RUNNER_TEMP/deploy-repo"
          if [ -n "$TAG" ]; then
            docker rmi "$IMAGE:$TAG" > /dev/null 2>&1 || true
          fi
````

### `deploy/github-actions/mongodb-mcp/publish.yaml`

Goes into the repo of the MongoDB MCP server as `.github/workflows/publish.yaml` (G2).

````yaml
# Publish: builds the MongoDB MCP server image, pushes it to the registry, and writes
# the new tag into the stage settings file of the data agent.
#
# This file belongs into the repo of the MongoDB MCP server on the company GitHub, as
#   .github/workflows/publish.yaml
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
# It starts by itself when code is pushed to branch master (or main, if that
# is what this repo calls its branch), and by hand with
# the button "Run workflow" on the repo's "Actions" page.

name: Publish

on:
  push:
    branches:
      - master
      - main
    # A push that changes only these files does not start a build.
    paths-ignore:
      - 'docs/**'
      - 'tests/**'
      - '.github/**'
      - '**.md'
  workflow_dispatch:

permissions:
  contents: read

# Two runs of this workflow never work at the same time. The second one waits.
concurrency:
  group: data-agent-publish-mongodb-mcp
  cancel-in-progress: false

env:
  REGISTRY: dice-docker-local.bart.sec.samsung.net
  IMAGE: dice-docker-local.bart.sec.samsung.net/cosmo-mongodb-mcp-server
  # The folder name the Dockerfile expects (COPY ./cosmo-mongodb-mcp-server ...).
  CODE_DIR: cosmo-mongodb-mcp-server
  # The one line of the config.yaml inside the image.
  SERVER_PORT: "10420"
  # The block of the settings file that gets the tag.
  PROGRAM: mongodbMcp
  # Where the settings files are: the backend repo, branch master.
  DEPLOY_REPO: GT8-AutomationVision/cosmo-data-agent-backend
  DEPLOY_BRANCH: master
  VALUES_FILE: deploy/argocd/environments/stage/data-agent.yaml

jobs:
  publish:
    # Only on the company GitHub. A copy of this repo on github.com has no
    # build machines, so there the job is skipped.
    if: github.server_url != 'https://github.com'
    # The build machines of the company, the same ones the defect agent uses.
    runs-on: [code-linux, code-xlarge]
    timeout-minutes: 45
    steps:
      - name: Check the keys
        env:
          DOCKER_USERNAME: ${{ secrets.DOCKER_USERNAME }}
          DOCKER_PASSWORD: ${{ secrets.DOCKER_PASSWORD }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          missing=0
          for key in DOCKER_USERNAME DOCKER_PASSWORD GITOPS_REPO_TOKEN; do
            if [ -z "${!key}" ]; then
              echo "::error::The secret $key is missing in this repo (guide, Part E)"
              missing=1
            fi
          done
          exit "$missing"

      - name: Get the code
        uses: actions/checkout@v4
        with:
          path: ${{ env.CODE_DIR }}

      - name: Name the image
        id: tag
        run: |
          set -euo pipefail
          # The date in Korea, then the commit. The same form as the tags made by hand.
          TAG="$(TZ=Asia/Seoul date +%Y.%m.%d)-$(git -C "$CODE_DIR" rev-parse --short=7 HEAD)"
          echo "tag=$TAG" >> "$GITHUB_OUTPUT"
          echo "Image: $IMAGE:$TAG"

      - name: Set up the builder
        uses: code-actions/docker-setup-buildx-action@v3
        with:
          name: data-agent-mongodb-mcp-${{ github.run_id }}
          driver: docker-container
          use: true

      - name: Log in to the registry
        uses: code-actions/docker-login-action@v1
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      # A tag is never used for other content. If this commit was built today
      # already, the image in the registry is kept and only the tag is written.
      - name: Look whether the registry has this tag already
        id: registry
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          if docker buildx imagetools inspect "$IMAGE:$TAG" > /dev/null 2>&1; then
            echo "found=true" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is in the registry already. It is not built again."
          else
            echo "found=false" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is not in the registry yet. It is built now."
          fi

      # The same build folder as in Part A of the deploy guide: the code in a
      # folder of its own, a config.yaml of one line beside it, and a list of
      # things that stay out of the image.
      - name: Prepare the build folder
        if: steps.registry.outputs.found != 'true'
        run: |
          set -euo pipefail
          if [ ! -f "$CODE_DIR/Dockerfile" ]; then
            echo "::error::This repo has no Dockerfile in its top folder (guide, Check 12)"
            exit 1
          fi
          echo "server_port: $SERVER_PORT" > config.yaml
          cat > .dockerignore <<'EOF'
          **/.git
          **/.github
          **/__pycache__
          **/logs
          **/tests
          **/docs
          */temp
          */deploy
          */config.yaml
          */DEPLOY*
          */ARGOCD*
          */defect-studio-backend-service
          */defect-studio-train-service
          */mvp-vision-ai-platform
          */argocd-application-repository
          EOF

      - name: Build the image
        if: steps.registry.outputs.found != 'true'
        uses: code-actions/docker-build-push-action@v5
        with:
          context: .
          file: ${{ env.CODE_DIR }}/Dockerfile
          # Keep the image on the build machine for now. It is pushed two steps later.
          load: true
          push: false
          tags: ${{ env.IMAGE }}:${{ steps.tag.outputs.tag }}

      # Before the image leaves the build machine: it must hold the one-line
      # config.yaml and nothing from the exclude list. The content of the file
      # is never printed, in case it is the wrong one.
      - name: Look into the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          inside="$(docker run --rm "$IMAGE:$TAG" cat config.yaml)"
          if [ "$inside" != "server_port: $SERVER_PORT" ]; then
            echo "::error::The config.yaml inside the image is not the one-line file. The image is not pushed."
            exit 1
          fi
          if docker run --rm "$IMAGE:$TAG" test -e tests; then
            echo "::error::The folder tests is inside the image, so the exclude list was not used. The image is not pushed."
            exit 1
          fi
          echo "config.yaml has its one line, and the exclude list was used."

      - name: Push the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          docker push "$IMAGE:$TAG"

      - name: Write the tag into the stage settings
        env:
          TAG: ${{ steps.tag.outputs.tag }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          work="$RUNNER_TEMP/deploy-repo"
          rm -rf "$work"
          git clone --quiet --branch "$DEPLOY_BRANCH" \
            "https://x-access-token:${GITOPS_REPO_TOKEN}@github.sec.samsung.net/${DEPLOY_REPO}.git" "$work"
          cd "$work"
          if [ ! -f deploy/ci/set_image_tag.py ]; then
            echo "::error::deploy/ci/set_image_tag.py is not on branch $DEPLOY_BRANCH of $DEPLOY_REPO (guide, F1)"
            exit 1
          fi
          git config user.name "data-agent-ci"
          git config user.email "data-agent-ci@noreply.sec.samsung.net"
          # Another workflow may write into the same file at the same moment.
          # Then the push is refused, and this loop starts again from the newest state.
          for attempt in 1 2 3 4 5; do
            git fetch --quiet origin "$DEPLOY_BRANCH"
            git reset --quiet --hard "origin/$DEPLOY_BRANCH"
            python3 deploy/ci/set_image_tag.py set "$VALUES_FILE" "$PROGRAM" "$TAG" | tee "$RUNNER_TEMP/change.txt"
            if git diff --quiet; then
              echo "The settings file has this tag already. Nothing to commit."
              break
            fi
            # "[skip ci]" tells GitHub not to start any workflow for this commit.
            git commit --quiet --all --message "[deploy] stage $PROGRAM image $TAG [skip ci]"
            if git push --quiet origin "HEAD:$DEPLOY_BRANCH"; then
              echo "Committed to $DEPLOY_BRANCH: $(git rev-parse --short=7 HEAD)"
              break
            fi
            if [ "$attempt" = 5 ]; then
              echo "::error::Could not push to $DEPLOY_BRANCH of $DEPLOY_REPO after 5 tries"
              exit 1
            fi
            sleep 3
          done
          {
            echo "### Stage"
            echo
            echo "Image: \`$IMAGE:$TAG\`"
            echo
            echo '```'
            cat "$RUNNER_TEMP/change.txt"
            echo '```'
          } >> "$GITHUB_STEP_SUMMARY"

      - name: Tidy up the build machine
        if: always()
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          rm -rf "$RUNNER_TEMP/deploy-repo"
          if [ -n "$TAG" ]; then
            docker rmi "$IMAGE:$TAG" > /dev/null 2>&1 || true
          fi
````

### `deploy/github-actions/milvus-mcp/publish.yaml`

Goes into the repo of the Milvus MCP server as `.github/workflows/publish.yaml` (G3).

````yaml
# Publish: builds the Milvus MCP server image, pushes it to the registry, and writes
# the new tag into the stage settings file of the data agent.
#
# This file belongs into the repo of the Milvus MCP server on the company GitHub, as
#   .github/workflows/publish.yaml
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
# It starts by itself when code is pushed to branch master (or main, if that
# is what this repo calls its branch), and by hand with
# the button "Run workflow" on the repo's "Actions" page.

name: Publish

on:
  push:
    branches:
      - master
      - main
    # A push that changes only these files does not start a build.
    paths-ignore:
      - 'docs/**'
      - 'tests/**'
      - '.github/**'
      - '**.md'
  workflow_dispatch:

permissions:
  contents: read

# Two runs of this workflow never work at the same time. The second one waits.
concurrency:
  group: data-agent-publish-milvus-mcp
  cancel-in-progress: false

env:
  REGISTRY: dice-docker-local.bart.sec.samsung.net
  IMAGE: dice-docker-local.bart.sec.samsung.net/cosmo-milvus-mcp-server
  # The folder name the Dockerfile expects (COPY ./cosmo-milvus-mcp-server ...).
  CODE_DIR: cosmo-milvus-mcp-server
  # The one line of the config.yaml inside the image.
  SERVER_PORT: "10422"
  # The block of the settings file that gets the tag.
  PROGRAM: milvusMcp
  # Where the settings files are: the backend repo, branch master.
  DEPLOY_REPO: GT8-AutomationVision/cosmo-data-agent-backend
  DEPLOY_BRANCH: master
  VALUES_FILE: deploy/argocd/environments/stage/data-agent.yaml

jobs:
  publish:
    # Only on the company GitHub. A copy of this repo on github.com has no
    # build machines, so there the job is skipped.
    if: github.server_url != 'https://github.com'
    # The build machines of the company, the same ones the defect agent uses.
    runs-on: [code-linux, code-xlarge]
    timeout-minutes: 45
    steps:
      - name: Check the keys
        env:
          DOCKER_USERNAME: ${{ secrets.DOCKER_USERNAME }}
          DOCKER_PASSWORD: ${{ secrets.DOCKER_PASSWORD }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          missing=0
          for key in DOCKER_USERNAME DOCKER_PASSWORD GITOPS_REPO_TOKEN; do
            if [ -z "${!key}" ]; then
              echo "::error::The secret $key is missing in this repo (guide, Part E)"
              missing=1
            fi
          done
          exit "$missing"

      - name: Get the code
        uses: actions/checkout@v4
        with:
          path: ${{ env.CODE_DIR }}

      - name: Name the image
        id: tag
        run: |
          set -euo pipefail
          # The date in Korea, then the commit. The same form as the tags made by hand.
          TAG="$(TZ=Asia/Seoul date +%Y.%m.%d)-$(git -C "$CODE_DIR" rev-parse --short=7 HEAD)"
          echo "tag=$TAG" >> "$GITHUB_OUTPUT"
          echo "Image: $IMAGE:$TAG"

      - name: Set up the builder
        uses: code-actions/docker-setup-buildx-action@v3
        with:
          name: data-agent-milvus-mcp-${{ github.run_id }}
          driver: docker-container
          use: true

      - name: Log in to the registry
        uses: code-actions/docker-login-action@v1
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      # A tag is never used for other content. If this commit was built today
      # already, the image in the registry is kept and only the tag is written.
      - name: Look whether the registry has this tag already
        id: registry
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          if docker buildx imagetools inspect "$IMAGE:$TAG" > /dev/null 2>&1; then
            echo "found=true" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is in the registry already. It is not built again."
          else
            echo "found=false" >> "$GITHUB_OUTPUT"
            echo "$IMAGE:$TAG is not in the registry yet. It is built now."
          fi

      # The same build folder as in Part A of the deploy guide: the code in a
      # folder of its own, a config.yaml of one line beside it, and a list of
      # things that stay out of the image.
      - name: Prepare the build folder
        if: steps.registry.outputs.found != 'true'
        run: |
          set -euo pipefail
          if [ ! -f "$CODE_DIR/Dockerfile" ]; then
            echo "::error::This repo has no Dockerfile in its top folder (guide, Check 12)"
            exit 1
          fi
          echo "server_port: $SERVER_PORT" > config.yaml
          cat > .dockerignore <<'EOF'
          **/.git
          **/.github
          **/__pycache__
          **/logs
          **/tests
          **/docs
          */temp
          */deploy
          */config.yaml
          */DEPLOY*
          */ARGOCD*
          */defect-studio-backend-service
          */defect-studio-train-service
          */mvp-vision-ai-platform
          */argocd-application-repository
          EOF

      - name: Build the image
        if: steps.registry.outputs.found != 'true'
        uses: code-actions/docker-build-push-action@v5
        with:
          context: .
          file: ${{ env.CODE_DIR }}/Dockerfile
          # Keep the image on the build machine for now. It is pushed two steps later.
          load: true
          push: false
          tags: ${{ env.IMAGE }}:${{ steps.tag.outputs.tag }}

      # Before the image leaves the build machine: it must hold the one-line
      # config.yaml and nothing from the exclude list. The content of the file
      # is never printed, in case it is the wrong one.
      - name: Look into the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          inside="$(docker run --rm "$IMAGE:$TAG" cat config.yaml)"
          if [ "$inside" != "server_port: $SERVER_PORT" ]; then
            echo "::error::The config.yaml inside the image is not the one-line file. The image is not pushed."
            exit 1
          fi
          if docker run --rm "$IMAGE:$TAG" test -e tests; then
            echo "::error::The folder tests is inside the image, so the exclude list was not used. The image is not pushed."
            exit 1
          fi
          echo "config.yaml has its one line, and the exclude list was used."

      - name: Push the image
        if: steps.registry.outputs.found != 'true'
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          set -euo pipefail
          docker push "$IMAGE:$TAG"

      - name: Write the tag into the stage settings
        env:
          TAG: ${{ steps.tag.outputs.tag }}
          GITOPS_REPO_TOKEN: ${{ secrets.GITOPS_REPO_TOKEN }}
        run: |
          set -euo pipefail
          work="$RUNNER_TEMP/deploy-repo"
          rm -rf "$work"
          git clone --quiet --branch "$DEPLOY_BRANCH" \
            "https://x-access-token:${GITOPS_REPO_TOKEN}@github.sec.samsung.net/${DEPLOY_REPO}.git" "$work"
          cd "$work"
          if [ ! -f deploy/ci/set_image_tag.py ]; then
            echo "::error::deploy/ci/set_image_tag.py is not on branch $DEPLOY_BRANCH of $DEPLOY_REPO (guide, F1)"
            exit 1
          fi
          git config user.name "data-agent-ci"
          git config user.email "data-agent-ci@noreply.sec.samsung.net"
          # Another workflow may write into the same file at the same moment.
          # Then the push is refused, and this loop starts again from the newest state.
          for attempt in 1 2 3 4 5; do
            git fetch --quiet origin "$DEPLOY_BRANCH"
            git reset --quiet --hard "origin/$DEPLOY_BRANCH"
            python3 deploy/ci/set_image_tag.py set "$VALUES_FILE" "$PROGRAM" "$TAG" | tee "$RUNNER_TEMP/change.txt"
            if git diff --quiet; then
              echo "The settings file has this tag already. Nothing to commit."
              break
            fi
            # "[skip ci]" tells GitHub not to start any workflow for this commit.
            git commit --quiet --all --message "[deploy] stage $PROGRAM image $TAG [skip ci]"
            if git push --quiet origin "HEAD:$DEPLOY_BRANCH"; then
              echo "Committed to $DEPLOY_BRANCH: $(git rev-parse --short=7 HEAD)"
              break
            fi
            if [ "$attempt" = 5 ]; then
              echo "::error::Could not push to $DEPLOY_BRANCH of $DEPLOY_REPO after 5 tries"
              exit 1
            fi
            sleep 3
          done
          {
            echo "### Stage"
            echo
            echo "Image: \`$IMAGE:$TAG\`"
            echo
            echo '```'
            cat "$RUNNER_TEMP/change.txt"
            echo '```'
          } >> "$GITHUB_STEP_SUMMARY"

      - name: Tidy up the build machine
        if: always()
        env:
          TAG: ${{ steps.tag.outputs.tag }}
        run: |
          rm -rf "$RUNNER_TEMP/deploy-repo"
          if [ -n "$TAG" ]; then
            docker rmi "$IMAGE:$TAG" > /dev/null 2>&1 || true
          fi
````
