# Data agent: deploying it on the cluster with Argo CD

Written 2026-11-26. Stage first, then production.

Updated 2026-11-29, twice.

- After the seven checks: the branch of the company's backend repo is `master` (there is no
  `main`), and the database image is Postgres 17, the version the server runs today.
- On your request the same day: Milvus moves into the cluster too, with its Attu web page,
  and Postgres and Attu get doors so that you reach them from your PC. This added one check
  (Check 8) and four steps (C6, C7, D6, D7). The later steps of Part C and Part D moved up by
  two numbers: the stage test is C8 now, and the switch is D8.

Updated 2026-11-30, after your second round of checks.

- The registry login works now (Check 1).
- The Milvus on the server uses 12.69 GiB of memory. The chart allowed Milvus 8 GiB. It now
  keeps 12 GiB free for it and allows 24 GiB. MinIO went from 2 GiB to 4 GiB.
- The code folders on the server are where this guide assumed. A5 now names the frontend
  folder.
- Still missing from Check 8: the sizes of the three Milvus data folders. Step 1 there is now
  one line to paste.
- You confirmed that stage DICE has no SSO, only the stand-in login. The guide was built on
  that already. The sentences that left it open are gone (Check 4, and Decisions, point 3).
- Decisions, point 11 compares the doors with the way you reach MongoDB in Compass.
- Check 8, step 2 now says which node to take for `NODE-IP`: one that runs the defect agent.
  It also says why every node works.
- Part A has a new section, "How to paste the commands". The big boxes of A2 to A5 are cut
  into small pieces, each with its own "You should see". The commands are the same, with two
  changes: `rm -rf` names its folder in full, and the tag is printed before the build.
- A1 explains why the list of things to keep out of the images names folders of the defect
  agent.
- A5 is checked against the frontend `Dockerfile` and run script you showed me. Both fit,
  and nothing in them has to change. A5 got one more piece, a look into the built image.
- The database password is the simple word `cosmoData`, on stage and in production. You
  decided that on 2026-11-30: you wanted no password at all, or this word. C1 and D1 have it
  filled in, and Decisions, point 5 says what it means.

Updated 2026-12-02, after your first deployment to stage.

- The MinIO image is a different one. The server's `minio/minio:RELEASE.2023-03-20T20-16-18Z`
  cannot be downloaded any more, because MinIO took its own images off Docker Hub. You
  changed it to `scnd/minio-mirror:RELEASE.2025-09-07T16-13-09Z`, and stage runs with it.
  Decisions, point 10 says what this image is and what I checked.
- The four images are built and pushed. You showed me the four pushes on 2026-12-02, and
  every one ended with `digest: sha256:` and the `pushed` line. The tags are in A6. That
  also settles the open half of Check 1: your account may write to the registry.
- You showed me the whole folder `deploy/argocd/` of the company repo on 2026-12-02. Without
  the comments, which your copy does not have, it is line for line the same as the folder
  on this PC, with one exception. The `values.yaml` you showed still has the two old MinIO
  lines (`minio/minio` and `RELEASE.2023-03-20T20-16-18Z`). On branch `master` they have to
  be the two new lines before the next Sync.
- The owner of the company repo is `GT8-AutomationVision`. The two Application files and
  this guide have the full address now, and `YOUR-ORG` is gone. The production file has the
  four tags already (D2 done early).
- The Postgres database in the cluster is called `cosmoData` now, the name the backend uses
  on the server. You asked for that on 2026-12-02. The chart and every command in this guide
  say `cosmoData`. Production needs nothing more. Stage has a database with the old name
  `data_agent` already, so it needs one rename by hand:
  [Renaming the stage database to cosmoData](#renaming-the-stage-database-to-cosmodata-one-time).
- The Milvus database name was `cosmoData` from the start: the line `MILVUS_DB_NAME` in
  both values files. What a new Milvus does not have is the database itself. It is created
  in C7 (stage) and D7 (production).

No secret values are written here, with one exception: the database password `cosmoData`,
which you chose to be a simple word. Where another key or password is needed, the text says where to
copy it from.

## Contents

- [The short version](#the-short-version)
- [How the pieces work together](#how-the-pieces-work-together)
- [Words used](#words-used)
- [How the defect agent is deployed, and what the data agent copies](#how-the-defect-agent-is-deployed-and-what-the-data-agent-copies)
- [What you have today and what you will have](#what-you-have-today-and-what-you-will-have)
- [All names in one place](#all-names-in-one-place)
- [Decisions I made, and why](#decisions-i-made-and-why)
- [Before you start: eight checks](#before-you-start-eight-checks)
- [Part A: build the four images and push them](#part-a-build-the-four-images-and-push-them)
- [Part B: put the deployment files on branch master](#part-b-put-the-deployment-files-on-branch-master)
- [Part C: stage](#part-c-stage)
- [Part D: production](#part-d-production)
- [Later: a new version, a changed setting, going back](#later-a-new-version-a-changed-setting-going-back)
- [If something goes wrong](#if-something-goes-wrong)
- [What I could not check from here](#what-i-could-not-check-from-here)
- [What is still open after this](#what-is-still-open-after-this)
- [Appendix: every file](#appendix-every-file)

---

## The short version

Today the four data agent programs (frontend, backend, MongoDB MCP server, Milvus MCP server)
run as Docker containers on the server `10.240.35.180`, started by hand. After this guide they
run inside the DICE cluster, the same way the defect agent does, and Argo CD starts and updates
them.

The work, in order:

1. **Part A.** Build the four images on the server and push them to the company registry.
2. **Part B.** Put the deployment files on branch `master` of the backend repo. They are one
   folder, `deploy/argocd/`: a description of the data agent (a "Helm chart") and one settings
   file per environment. Let Argo CD read that repo. No new repo is created, and nothing is
   added to the defect agent's repo.
3. **Part C, stage.** Create one Secret and one Argo CD Application. Press Sync. Open the
   doors from your PC, copy the Milvus data in, and test at
   `https://stage.gtrai.sec.samsung.net/data-agent`. Nobody is interrupted.
4. **Part D, production.** The same in the production namespace. The pods start beside the old
   containers and nobody is sent to them yet. When the production Milvus has its data, one
   more Sync moves `https://dice.gtrai.sec.samsung.net/data-agent` from the server to the
   cluster.

Nine things run in the cluster afterwards, in each of the two environments:

- the four programs,
- a Postgres database of the data agent's own,
- a Milvus of the data agent's own. It has four parts: Milvus itself, etcd, MinIO and the
  Attu web page. These are the same four containers that `docker ps` shows on the server
  today.

Postgres and Milvus both start empty. You copy the Milvus data in from the server yourself.
C7 and D7 give the address to copy to.
The Postgres data is not copied unless you ask. The Postgres and the Milvus on
`10.240.35.180` are not used by the cluster.

From your PC you reach Postgres (with pgAdmin) and Attu (in a browser) through doors: fixed
port numbers on the cluster's machines, like `10.240.35.180:25110` on the server today.

MongoDB and the feature extractor stay where they are, and the programs in the cluster connect
to them.

Two things are not in the cluster files but are needed first: a small change in the backend
code (a database password setting, already made in this repo on 2026-11-26), and the answers to
a few questions I cannot decide from the files you gave me. Those are collected in
[Before you start](#before-you-start-eight-checks), so you find out before anything is
deployed.

---

## How the pieces work together

1. An **image** is a packed program. You build it once, give it a **tag** (a version name) and
   push it to the **registry**, which is a store for images. The cluster downloads it from
   there.
2. A **Helm chart** is a folder of YAML templates. It describes what should run: for the data
   agent, four programs, a Postgres database and a Milvus with their disks, the internal
   addresses between them, the doors from outside, and one forwarding rule. The templates
   have blanks.
3. A **values file** fills the blanks for one environment: which image tags, which database,
   which web address. There is one for stage and one for production. The chart is the same for
   both.
4. An **Argo CD Application** is one small object that says: "take this chart from this Git
   repo, fill it with this values file, and make this namespace look like the result".
5. **Sync** is the button that makes Argo CD do it. Argo CD compares Git with the cluster and
   creates or changes what differs.
6. Git is the source of truth. To change something later you change the values file in Git and
   press Sync. If you change an object by hand in the cluster, Argo CD shows it as "OutOfSync"
   and the next Sync puts it back.
7. Keys and passwords are the exception. They are **not** in Git. You create one **Secret** by
   hand in each namespace, and the chart only refers to it by name.

---

## Words used

| Word | Meaning |
|---|---|
| Cluster | The group of machines run by Kubernetes, where DICE and the defect agent live |
| Namespace | A named area inside the cluster. Production things are in `dice`, stage things in `dice-stage` |
| Image | A packed program with everything it needs. Made by `docker build` |
| Registry | The store for images. Here: `dice-docker-local.bart.sec.samsung.net` |
| Tag | The version name of an image, for example `2026.11.26-7561e6b` (date, then the Git commit) |
| Pod | One running copy of a program in the cluster. What a container is on the server |
| Deployment | The object that keeps a pod running and replaces it when you deploy a new tag |
| Service | A fixed internal name for a pod, for example `data-agent-backend`. Other pods use this name instead of an IP address |
| Secret | An object that holds keys and passwords. Pods receive them as environment variables |
| Disk claim (`PersistentVolumeClaim`) | A request for a disk that stays when a pod is replaced. A pod's own files are lost with the pod. The Postgres pod keeps its data on such a disk |
| Environment variable | A named setting handed to a program when it starts. All four programs can read their settings this way |
| `VirtualService` | The forwarding rule of the gateway: "paths starting with X go to Y" |
| Helm chart, values file | See the section above |
| Argo CD Application | See the section above. Shown as one tile in Argo CD |
| Sync | Make the cluster equal to Git |
| `OutOfSync` / `Synced` | Argo CD's answer to "does the cluster equal Git?" |
| `Missing` | The object is in Git but not yet in the cluster. Normal before the first Sync |
| `Progressing` / `Healthy` / `Degraded` | Starting, running fine, or failing to start |
| Sidecar | A small helper container that Istio adds to a pod. This is why a pod shows `2/2` containers although you deployed one. The pods that hold data (Postgres, Milvus, etcd, MinIO, Attu) are deployed without it and show `1/1` |
| Node | One machine of the cluster. Each node has an IP address of its own |
| Door (`NodePort`) | One port number that is opened on every node and leads to one program. From outside the cluster the address is `<IP of any node>:<number>`. The forwarding rule of the gateway is for web pages under a path of the shared address. A door is for everything else: a database, or a web page that needs an address of its own |
| etcd, MinIO | The two helpers Milvus cannot run without. etcd keeps the list of collections, MinIO keeps the vectors |
| Attu | The web page for looking into Milvus |

---

## How the defect agent is deployed, and what the data agent copies

Read from the files you gave me (`ARGOCD_DEFECT_DEPLOY.MD`, `ARGOCD_DEPLOYMENT.md`,
`argocd-application-repository/`, `DEPLOY.md`, `DEPLOY_CONFIG_261121.md`).

| Fact about the defect agent | Value |
|---|---|
| Git repo Argo CD reads | `https://github.sec.samsung.net/GT8-AutomationVision/argocd-application-repository.git`, branch `main` |
| Chart folder | `charts/defect-studio` |
| Values files | `environments/stage/defect-studio.yaml`, `environments/production/defect-studio.yaml` |
| Argo CD Applications | `defect-stage` into namespace `dice-stage`, `defect-prod` into namespace `dice` |
| Argo CD project | `dice` |
| Sync | Stage: automatic. Production: by hand |
| Registry and images | `dice-docker-local.bart.sec.samsung.net/defect-studio-backend:<tag>`, `.../defect-studio-frontend:<tag>` |
| Permission to download images | A Secret named `regcred` in each namespace |
| Keys and passwords | Secrets `defect-studio-stage-secrets` and `defect-studio-prod-secrets`, created by hand, not in Git |
| Forwarding | One `VirtualService` on gateway `istio-system/platform-gateway`, for `stage.gtrai.sec.samsung.net` and `dice.gtrai.sec.samsung.net`. The same rule forwards `/auth/...` to the DICE login service |
| How images get built | GitHub Actions in the defect agent repos build, push, and write the new tag into the stage values file |

The data agent follows the same pattern: a chart and one values file per environment, two
Applications, the same Argo CD project and the same two namespaces.

Five differences:

- **The data agent's deployment files are not in a repo of their own.** They live in the
  backend repo, in the folder `deploy/argocd/`. Nothing is added to the defect agent's repo.
  The price is two settings in Argo CD, made once: Argo CD has to be able to read the backend
  repo (B3), and project `dice` has to accept it (B4).
- The data agent has four programs, a Postgres of its own and a Milvus of its own, so its
  chart has nine Deployments. The defect agent has no database of its own: it keeps its data
  in a database on DICE's Postgres.
- The data agent has doors from outside the cluster, for pgAdmin and Attu. Nothing in the
  files you gave me shows that DICE or the defect agent has one, so this is new for this
  cluster. Check 8 and C6 test it.
- Its images are built and pushed by hand for now (Part A). GitHub Actions can come later.
- Stage is synced by hand too, so that nothing happens before you press the button.

DICE itself (Application `dice`, described in `ARGOCD_DICE_DEPLOY.MD`) is deployed differently:
its chart lives inside the DICE code repo and its tags are set as parameters in Argo CD. I did
not copy that, because the defect agent's way is simpler and closer to what the data agent is.

---

## What you have today and what you will have

| Piece | Today | After Part D |
|---|---|---|
| Frontend (port 13080) | Container on `10.240.35.180` | Pod `data-agent-frontend` in the cluster |
| Backend (port 18080) | Container on `10.240.35.180` | Pod `data-agent-backend` in the cluster |
| MongoDB MCP server (port 10420) | Container on `10.240.35.180` | Pod `data-agent-mongodb-mcp` in the cluster |
| Milvus MCP server (port 10422) | Container on `10.240.35.180` | Pod `data-agent-milvus-mcp` in the cluster |
| Postgres (chats, accounts, admins) | `10.240.35.180:5432`, database `cosmoData` | Pod `data-agent-postgres` in the cluster, with its own disk. New and empty. The one on the server is not used any more |
| Milvus, with etcd and MinIO | Three containers on `10.240.35.180`, port 19530 | Pods `data-agent-milvus`, `data-agent-milvus-etcd` and `data-agent-milvus-minio` in the cluster, each with its own disk. New and empty, then filled with a copy of the server's data. The one on the server is not used any more |
| Attu | Container on the server, `http://10.240.35.180:25110` | Pod `data-agent-attu` in the cluster, `http://<IP of a node>:30110` |
| pgAdmin on your PC | Connects to `10.240.35.180:5432` | Connects to `<IP of a node>:30432`, and is asked for the password `cosmoData` |
| MongoDB | `dev.gtrai.sec.samsung.net:27017` | Unchanged |
| Feature extractor | `10.240.28.235:24502` | Unchanged |
| Object storage | Bucket `cosmo-storage` | Unchanged |
| Forwarding rule on DICE | `VirtualService` `data-agent`, made by hand, sends `/data-agent` to `10.240.35.180:13080` | Same name, now made by Argo CD, sends `/data-agent` to the frontend pod |
| Settings | One `config.yaml` per program, copied into the image | Values file in Git, plus one Secret |
| Starting and updating | `docker build` and `docker run` by hand on the server | Change a tag in Git, press Sync |

How a request travels afterwards:

```
Browser
   |   https://stage.gtrai.sec.samsung.net/data-agent     (stage)
   |   https://dice.gtrai.sec.samsung.net/data-agent      (production)
   v
Gateway (platform-gateway)
   |   /data-agent ...  ->  frontend                (new rule, from the data agent chart)
   |   /auth/...        ->  DICE login service      (existing rule of the defect agent)
   v
--------------------------- inside the cluster ---------------------------
frontend :13080  ->  backend :18080  ->  mongodb-mcp :10420  ->  MongoDB            (outside)
                          |          ->  milvus-mcp  :10422  ->  milvus :19530      (inside)
                          |                                  ->  feature extractor  (outside)
                          |                                  ->  object storage     (outside)
                          +->  postgres :5432, with its own disk                    (inside)
                          +->  object storage                                       (outside)
                          +->  language model, mlp-service.n10.sr-cloud.com         (outside)

milvus :19530  ->  etcd :2379 and MinIO :9000, each with its own disk               (inside)
attu :3000     ->  milvus :19530                                                    (inside)

Your PC, not through the gateway but through a door on any node:
   pgAdmin  ->  <node IP>:31432 (stage)  or  :30432 (production)  ->  postgres :5432
   Browser  ->  <node IP>:31110 (stage)  or  :30110 (production)  ->  attu :3000
   Copying  ->  <node IP>:31530 (stage)  or  :30530 (production)  ->  milvus :19530
```

Through the gateway only the frontend is reachable. The backend, the two MCP servers, etcd
and MinIO have internal names only. Postgres, Attu and Milvus have an internal name and, in
addition, a door from outside.

---

## All names in one place

| Thing | Stage | Production |
|---|---|---|
| Web address | `https://stage.gtrai.sec.samsung.net/data-agent` | `https://dice.gtrai.sec.samsung.net/data-agent` |
| Namespace | `dice-stage` | `dice` |
| Argo CD Application | `data-agent-stage` | `data-agent-prod` |
| Values file | `deploy/argocd/environments/stage/data-agent.yaml` | `deploy/argocd/environments/production/data-agent.yaml` |
| Secret (made by hand) | `data-agent-stage-secrets` | `data-agent-prod-secrets` |
| Postgres | Pod `data-agent-postgres` in `dice-stage`, database `cosmoData`, new and empty | Pod `data-agent-postgres` in `dice`, database `cosmoData`, new and empty |
| Milvus | Pod `data-agent-milvus` in `dice-stage`. New and empty, then a copy of the server's data (C7) | Pod `data-agent-milvus` in `dice`. New and empty, then a copy of the server's data (D7) |
| Door for pgAdmin | `<IP of a node>:31432` | `<IP of a node>:30432` |
| Door for Attu | `http://<IP of a node>:31110` | `http://<IP of a node>:30110` |
| Door for Milvus itself | Host `<IP of a node>`, port `31530`, database `cosmoData`, no user and no password | Host `<IP of a node>`, port `30530`, database `cosmoData`, no user and no password |
| Database password | `cosmoData` | `cosmoData`, the same |
| Forwarding rule (`VirtualService`) | `data-agent-stage` | `data-agent` |
| Signing secret is copied from | Secret `dice-stage-runtime`, key `service-jwt` | Secret `dice-runtime`, key `service-jwt` |
| Login | The stand-in login of stage DICE: you type a login ID, without a password. Stage has no SSO | Samsung SSO, as today |

The same in both:

| Thing | Value |
|---|---|
| Git repo and branch | The backend repo on the company GitHub, `cosmo-data-agent-backend`, branch `master` |
| Folder with all deployment files | `deploy/argocd/` |
| Chart folder | `deploy/argocd/charts/data-agent` |
| Argo CD project | `dice` |
| Registry | `dice-docker-local.bart.sec.samsung.net` |
| Images you build | `cosmo-data-agent-backend`, `cosmo-data-agent-frontend`, `cosmo-mongodb-mcp-server`, `cosmo-milvus-mcp-server` |
| Images that are not yours | `postgres:17-alpine`, `milvusdb/milvus:v2.4.5`, `scnd/minio-mirror:RELEASE.2025-09-07T16-13-09Z` and `zilliz/attu:v2.6.1` from `docker-remote.bart.sec.samsung.net`, and `coreos/etcd:v3.5.5` from `quay-docker-remote.bart.sec.samsung.net`. Milvus, Attu and etcd are exactly what the server runs. MinIO is newer than the server's (Decisions, point 10). Nothing to build |
| Objects the chart creates | Nine Deployments: `data-agent-backend`, `data-agent-frontend`, `data-agent-mongodb-mcp`, `data-agent-milvus-mcp`, `data-agent-postgres`, `data-agent-milvus`, `data-agent-milvus-etcd`, `data-agent-milvus-minio`, `data-agent-attu`. Eight internal Services with the same names (all but Attu). Three doors: `data-agent-postgres-external`, `data-agent-attu-external`, `data-agent-milvus-external`. Four disk claims: `data-agent-postgres-data`, `data-agent-milvus-data`, `data-agent-milvus-etcd-data`, `data-agent-milvus-minio-data`. One `VirtualService` |
| IP of a node (`NODE-IP`) | Kubernetes Dashboard, namespace `dice`, "Pods", a pod whose name starts with `defect-studio`, the link in its line "Node", then the line "InternalIP". Any node will do, for every door. You write one down in Check 8, step 2 |

---

## Decisions I made, and why

You asked for one way, not a list of options. These are the choices built into the files.

1. **All deployment files live in the backend repo, in `deploy/argocd/`.** You decided this on
   2026-11-26: not the defect agent's repo, no new repo, and one place for all four programs
   instead of one per program. One place keeps it at one chart and two Applications. It has
   three consequences:
   - Argo CD reads one fixed branch, `master`. Deployment files count only there. The rule is at
     the start of [Part B](#part-b-put-the-deployment-files-on-branch-master).
   - The backend repo also holds the settings of the frontend and of the two MCP servers.
   - A new image tag is a commit in the backend repo, also when the new image is the
     frontend's.

   The two Applications stay in Argo CD project `dice`. That project already allows the two
   namespaces, as `defect-stage` and `defect-prod` show. It only has to accept one more repo
   (B4).

2. **The data agent gets a Postgres of its own in the cluster.** You decided this on
   2026-11-26: deploy Postgres too, and do not use the one on `10.240.35.180`. Postgres holds
   the data agent's own memory (chats, accounts, admins, approvals), so it belongs to the data
   agent's deployment. It is part of the same chart. I did not put the data into DICE's
   Postgres, which is what the defect agent does, so that the data agent depends on no other
   product's database.

   MongoDB is a different case and stays where it is. It is data the agent looks into, not
   its own memory. Until 2026-11-29 this guide said the same about Milvus. Point 10 changes
   that.

3. **Stage and production each have their own database.** It follows from point 2, because
   each namespace gets its own Postgres pod. It also has to be so, for two reasons from the
   code:
   - Stage DICE has no SSO. You confirmed that on 2026-11-30. Its login is a stand-in, which
     this guide calls the login simulator: a person on its allow list types a login ID and is
     logged in as that ID, without a password
     (`mvp-vision-ai-platform/web-auth/app/dev-login`). On a shared database, anyone on that
     list could type a colleague's ID and read that colleague's real chats, or type an admin's
     ID and be an admin.
   - When the backend starts, it marks every session as "not running"
     (`data_agent/infra/session_lock.py`, `initialize`). Two backends on one database disturb
     each other every time one of them restarts.

4. **Both databases start empty.** Nothing is copied from the server. For production this
   means that accounts and approvals start again and that today's chats are not shown after
   the switch. They stay on the server, untouched. Part D says this again where it matters,
   and how to ask for a copy if you want one.

5. **How the database is set up, and why.**
   - **Its data is on a disk that Argo CD never deletes**, not even when the Application is
     deleted. The claim carries the same two markings as the disk of DICE's own database.
   - **The disk comes from the storage class `nfs-csi`, and the image is `postgres:17-alpine`.**
     The disk is the kind the defect agent's Temporal database uses in this cluster, with the
     same image one version older (`16-alpine`), so the combination is known to work here.
     The version is 17 because the Postgres on `10.240.35.180` is 17 (Check 6, 2026-11-29).
     The backend runs on that version today, and copying data into an older version than it
     came from is not supported. The version has to be right before the first start: changing
     it later means moving the data.
   - **It has a password, and the password is the simple word `cosmoData`**, the same on
     stage and in production. You decided that on 2026-11-30: you wanted no password at
     all, or this word. I took the word, for two reasons. The chart and the Postgres image
     both expect a password, so a word needs no change anywhere, while "no password" needs
     changes in the chart. And a word still stops a program that tries the door without
     knowing anything.
   - **What a simple word does not do.** It does not stop a person. Everyone who reads this
     guide, or who guesses the name of your other databases, knows it. With the door for
     pgAdmin open, such a person can read and change the chats and can make themselves an
     admin. The backend on the server connects to its Postgres without any password today,
     so this is not weaker than what you have. Two ways to tighten it later are in
     [What is still open](#what-is-still-open-after-this), item 14.
   - **The backend sends the password.** It could not send one before. I added that setting
     on 2026-11-26 (`POSTGRESQL_DB_PASSWORD`, in `common/config.py` and
     `data_agent/infra/postgresql_client.py`). Without a password setting nothing changes for
     the containers on the server.
   - **It is one pod, with no copy and no backup.** If the machine it runs on fails, the data
     agent is down until the pod is started elsewhere, and the data is as safe as the disk. A
     regular backup is the first thing to add afterwards. It is in
     [What is still open](#what-is-still-open-after-this).

6. **Keys and passwords are not inside the images.** Today each image contains its
   `config.yaml` with the keys. That is acceptable for an image that never leaves the server.
   An image in the shared registry can be downloaded by everyone who can use the registry.
   So the cluster images contain a `config.yaml` of one line, and every other setting arrives
   as an environment variable: plain ones from the values file, secret ones from the Secret.
   All three Python programs already support this (`common/config.py` in each). I checked it
   on this PC: each one loads its settings from a one-line file plus environment variables,
   and the backend names the missing setting when one is left out.

7. **Health checks only ask "is the port open".** The backend's `GET /health` asks Postgres and
   the object storage on every call and writes log lines each time. The MCP servers' `/health`
   asks MongoDB or Milvus. A health check that depends on another system restarts a healthy
   program when that other system is slow. The backend opens its port only after it has reached
   Postgres and created its tables, so "the port is open" already means "it started properly".
   The frontend is asked for a real page instead, which also catches an image built with the
   wrong base path. Postgres is asked with its own tool, `pg_isready`. Milvus and MinIO are
   asked for their own health pages.

8. **One backend, and `Recreate`.** Because of the lock reset in point 3, the old backend pod
   is stopped before the new one starts. A deploy therefore interrupts the backend for about
   a minute, and answers that are being written at that moment are cut. The same happens today
   when you restart the container.

9. **The production switch is one Sync.** The production forwarding rule in the chart has the
   same name as the rule you made by hand (`data-agent`). When Argo CD applies it, the existing
   rule is overwritten in place. There is no moment with two rules or with none.

10. **The data agent gets a Milvus of its own in the cluster, one for stage and one for
    production.** You decided both on 2026-11-29. Each is the same set that runs on the
    server: Milvus `v2.4.5` in its "standalone" form, etcd `v3.5.5`, MinIO, and Attu `v2.6.1`,
    with the settings of Milvus's own docker-compose file. I kept the versions and the layout
    on purpose. It is the combination your data was written with.
    - **MinIO is the one part in another version.** The server runs
      `minio/minio:RELEASE.2023-03-20T20-16-18Z`. MinIO took its own images off Docker Hub,
      so the cluster could not download that one, and the Sync failed. On 2026-12-02 you
      changed it to `scnd/minio-mirror:RELEASE.2025-09-07T16-13-09Z`. That is a copy of the
      last image MinIO published, kept by another Docker Hub account that has nothing to do
      with MinIO. I compared it on 2026-12-02 with three more copies of the same release kept
      by accounts that have nothing to do with each other. One of them was made two weeks
      after the release. All four have the same content, byte for byte. I could not compare
      it with MinIO's own image, because MinIO's registries refuse the download.
      Milvus speaks to MinIO the same way in both versions. A newer MinIO reads a disk that
      an older one wrote, not the other way round: once the MinIO disk holds data, do not go
      back to an older MinIO image.
    - **A new Milvus is empty.** You decided on 2026-11-29 that the data is copied from the
      server, and that you do the copy yourself, outside this guide. C7 (stage) and D7
      (production) give the address to copy to, and say what has to be there afterwards. The
      copy comes before the tests and before the switch.
    - **The Milvus MCP server reads the Milvus of its own environment.** The chart sets the
      address. Stage no longer reads production's vectors.
    - **Milvus and its MinIO have no password**, as on the server. MinIO has no door: only
      pods inside the cluster reach it. Milvus has a door (next point).
    - **Three more disks per environment**, all of the kind `nfs-csi` and all protected like
      the Postgres disk. I did not use the two `rook-ceph` kinds from your Check 7. A note in
      the DICE chart says that an incident in the `rook-cephfs` pool once took a database
      down, and that DICE keeps its own database on `nfs-csi` because of it.

11. **Doors from your PC are Services of type `NodePort`.** You asked on 2026-11-29 to reach
    Attu and Postgres from your PC. The gateway cannot do that: it forwards web pages under a
    path of the shared address. Postgres is not a web page, and Attu cannot live under a
    path. A door gives each of them an address of the kind you use today, an IP and a port.
    - **It is the kind of address you type into MongoDB Compass today**: a host and a port,
      there `dev.gtrai.sec.samsung.net` and `27017`. pgAdmin gets a host and a port in the
      same way, and so does anything that talks to Milvus. Two things look different. The
      host is the IP of a node and not a name, because I know of no name that stands for a
      node. And the port is not the usual one (5432, 19530) but a number from 30000 to 32767, because
      Kubernetes opens doors only in that range.
    - Three doors per environment: Postgres (for pgAdmin), Attu (for a browser), and Milvus
      itself (for copying the data in, and for programs outside the cluster that write
      vectors).
    - The numbers are fixed, so that the addresses never change: 31432, 31110 and 31530 on
      stage, 30432, 30110 and 30530 in production.
    - **What a door exposes.** Everyone in the company network who knows the address can use
      it. Postgres asks for its password, and that is the simple word `cosmoData` (point 5),
      so it protects little. Attu and Milvus ask for nothing, so whoever reaches
      them can read and delete vectors. This is how it is on the server today, where ports
      25110 and 19530 are open. It is not something new. A door is one line in the values
      file, and the number 0 closes it.

12. **The pods that hold data run without the Istio sidecar**: Postgres, Milvus, etcd, MinIO
    and Attu. A door leads from outside straight to a pod. A sidecar can be set up to refuse
    visitors that do not come from another sidecar, and that setting I cannot see. Without
    the sidecar a door works either way, and the four programs still reach the databases.
    It is one switch, `dataPodsIstioSidecar`, in the chart's `values.yaml`.

### What stage shares with production

Read this once, so it does not surprise you later. Stage has its own chats, accounts and
admins, and its own Milvus with its own copy of the vectors. The rest is the same as
production, because there is only one of each:

| Shared | Consequence |
|---|---|
| MongoDB | A question on stage reads the real data. A tool call that changes data changes the real data |
| Bucket `cosmo-storage` | Files uploaded on stage are stored next to the production ones, under their own session IDs |
| Language model | Stage questions use the same model service and quota |

If a separate stage copy of MongoDB exists, the address to change is in the `mongodbMcp.env`
lines of `deploy/argocd/environments/stage/data-agent.yaml`.

---

## Before you start: eight checks

Do these first. Each takes a few minutes, and each one can stop the whole plan, so it is better
to know now.

**Results, 2026-11-29 and 2026-11-30.** Two things are still open: step 3 of Check 4, and
the three folder sizes of Check 8.

| Check | Result |
|---|---|
| 1. Registry | Passed on 2026-11-30: `Login Succeeded`, with the user `m.alenova` and a key as the password. The server remembers the login, so the pushes of Part A do not ask again. The account may write as well: all four pushes of 2026-12-02 went through |
| 2. Branch and Argo CD | Passed. The branch is `master`, not `main`. This guide and the two Application files say `master` now |
| 3. `/data-agent` free on stage | Passed |
| 4. Stage login | Steps 1 and 2 passed. Step 3 is open: the form has to be sent with its button |
| 5. Outside systems | Passed, three times `True` |
| 6. Values | Passed. Every line of the two values files equals the server. The server's Postgres is version 17, so the chart uses 17 too. The container list of 2026-11-30 shows the same names and images again |
| 7. Disk and command line | Passed |
| 8. The Milvus on the server, and a node's address | Partly done on 2026-11-30. Step 1: the memory is known (Milvus 12.69 GiB, etcd 100 MiB, MinIO 1.3 GiB, Attu 163 MiB) and the chart is changed for it. The three folder sizes are missing. Step 2: you saw that every node has an address of its own. Any one of them will do, and the step now says to take a node that runs the defect agent. Step 3: no result yet |

### Check 1. Can you push images to the registry?

On the server `10.240.35.180`:

```bash
sudo docker login dice-docker-local.bart.sec.samsung.net
```

It asks for a user name and a password. Use your account of the company Artifactory
(`bart.sec.samsung.net`). If the password is refused, create an "identity token" on the
Artifactory web page (your profile, top right) and use the token as the password.

**You should see:** `Login Succeeded`.

This proves the account works. Whether it may *write* to `dice-docker-local` only shows at the
first push in Part A. If that push answers `denied` or `unauthorized`, your account has no
write permission there. The defect agent uses a build account for this (the GitHub secrets
`DOCKER_USERNAME` and `DOCKER_PASSWORD` in its workflows). Ask the person who manages them for
write permission for your account, or for that account.

### Check 2. Can you change branch `master` of the backend repo, and Argo CD's settings?

1. Open the backend repo `cosmo-data-agent-backend` on the company GitHub and open the branch
   selector at the top left of the file list.
   **You should see:** a branch called `master`.
2. With `master` selected, open a small file, for example `README.md`, and look for the pencil
   symbol at the top right of the file. Do not change anything.
   **You should see:** the pencil can be pressed. If GitHub says the branch is protected,
   changes to it go through a pull request. That works too. It is one more click each time.
3. In Argo CD, open "Settings" in the left bar.
   **You should see:** "Repositories" with a `+ CONNECT REPO` button, and "Projects" with the
   project `dice` in it. Open `dice`. The boxes on that page should offer an `EDIT` button. Do
   not change anything yet.

If there is no `master`, or it is not yours to change, read the last paragraph of B2: any branch
that keeps its name will do. If step 3 is not possible with your account, ask the person who
can do B3 and B4 for you.

### Check 3. Is `/data-agent` free on the stage address?

1. Open `https://stage.gtrai.sec.samsung.net/data-agent` in a browser.
   **You should see:** an error page or a "not found" page. Not a working product.
2. In the Kubernetes Dashboard, set the namespace selector to "All namespaces", open
   "Custom Resource Definitions" in the left menu, then `VirtualService`.
   **You should see:** no object with `data-agent` in its name, except the one named
   `data-agent` in namespace `dice`. That one is the production rule you made by hand.

### Check 4. Can you log in on stage DICE?

1. Open `https://stage.gtrai.sec.samsung.net/auth/session`.
   **You should see:** a short text starting with `{"authenticated":`. This proves that the
   login service answers under `/auth` on the stage address.
2. Open `https://stage.gtrai.sec.samsung.net/auth/login`.
   **You should see:** a small form that asks for a login ID. That is the login simulator.
   Type your own login ID in lower case, without `@samsung.com`. If there is a second box,
   leave it on `User`. Then press the blue button `로그인`. Only the button logs you in.
   The browser then goes to another page, usually the stage home page. That is expected.
3. Open `https://stage.gtrai.sec.samsung.net/auth/session` again.
   **You should see:** `"authenticated":true` and your ID.

If step 2 answers `{"error":"forbidden"}`, your ID is not on the simulator's allow list. The
list is the setting `DEV_LOGIN_ALLOWED_IDS` of the stage login service. It is set in the Argo CD
Application of stage DICE, under `webAuth.env`. Add your ID there, or ask the person who
looks after stage DICE.

Stage has no Samsung SSO, so no SSO page appears in this check. The form is the whole login
on stage. It does not prove who you are. It only puts the ID you typed into the pass that the
data agent reads. That is enough for testing, and it is the reason stage has a database of
its own (Decisions, point 3).

### Check 5. Do the outside systems accept connections from other machines?

On the server the containers reach most of these systems on the same machine. From the cluster
the MCP pods come over the network, and a firewall could refuse them. From your company PC, in
PowerShell:

```powershell
Test-NetConnection 10.240.35.180 -Port 19530
Test-NetConnection 10.240.28.235 -Port 24502
Test-NetConnection dev.gtrai.sec.samsung.net -Port 27017
```

**You should see:** `TcpTestSucceeded : True` three times.

Your PC is not the cluster, so this is a hint and not a proof. `True` means the machine does
not block that port for others. `False` usually means the cluster will be refused too. In that
case open the port on that machine first, the way port 13080 was opened
(`sudo firewall-cmd --add-port=19530/tcp --permanent`, then `sudo firewall-cmd --reload`, or
`sudo ufw allow 19530/tcp`).

Postgres is not in this list. The database is inside the cluster. Since 2026-11-29 Milvus is
inside the cluster too, so its line (port 19530) no longer matters for the pods.

### Check 6. Do the values I wrote match what runs today?

I filled the two values files from the `config.yaml` files in the repos on this PC. What counts
is what runs on the server. Print the three files there:

```bash
sudo docker ps --format 'table {{.Names}}\t{{.Image}}'
sudo docker exec data_agent_backend cat /home/work/cosmo-data-agent-backend/config.yaml
sudo docker exec mongodb_mcp_server cat /home/work/cosmo-mongodb-mcp-server/config.yaml
sudo docker exec milvus_mcp_server cat /home/work/cosmo-milvus-mcp-server/config.yaml
```

The first line lists the containers. If a container has another name on your server, use that
name in the lines below it. The output contains keys, so do not paste it anywhere.

Keep the output open. This table says where each line goes. "Values file" means both
`deploy/argocd/environments/stage/data-agent.yaml` and `deploy/argocd/environments/production/data-agent.yaml`.

Backend `config.yaml`:

| Line in `config.yaml` | Goes to | Name there |
|---|---|---|
| `server_port` | Nowhere. The chart sets 18080 | |
| `root_model_openapi.model` | Values file, `backend.env` | `ROOT_MODEL_OPENAPI_MODEL` |
| `root_model_openapi.endpoint` | Values file, `backend.env` | `ROOT_MODEL_OPENAPI_ENDPOINT` |
| `root_model_openapi.model_id` | Values file, `backend.env` | `ROOT_MODEL_OPENAPI_MODEL_ID` |
| `root_model_openapi.client_key` | Secret | `root-model-client-key` |
| `root_model_openapi.pass_key` | Secret | `root-model-pass-key` |
| `title_model_openapi.model` | Values file, `backend.env` | `TITLE_MODEL_OPENAPI_MODEL` |
| `title_model_openapi.endpoint` | Values file, `backend.env` | `TITLE_MODEL_OPENAPI_ENDPOINT` |
| `title_model_openapi.model_id` | Values file, `backend.env` | `TITLE_MODEL_OPENAPI_MODEL_ID` |
| `title_model_openapi.client_key` | Secret | `title-model-client-key` |
| `title_model_openapi.pass_key` | Secret | `title-model-pass-key` |
| `mongodb_mcp.host`, `.port` | Nowhere. The chart points the backend at the MCP pods | |
| `milvus_mcp.host`, `.port` | Nowhere. Same | |
| `postgresql_db.*` | Nowhere. The chart points the backend at the Postgres pod of the same environment | The password is new: the word `cosmoData`, put into the Secret in C1 and D1 |
| `object_storage.bucket`, `.endpoint` | Values file, `backend.env` and `milvusMcp.env` | `OBJECT_STORAGE_BUCKET`, `OBJECT_STORAGE_ENDPOINT` |
| `object_storage.access_key` | Secret | `s3-access-key` |
| `object_storage.secret_key` | Secret | `s3-secret-key` |
| `auth.service_jwt_secret` | Production Secret only | `service-jwt-secret`. Stage has a different one, see C1 |
| `auth.service_jwt_issuer`, `.service_jwt_audience` | Nowhere. The chart sets `web-auth` and `dice-backend` | |

MongoDB MCP `config.yaml`:

| Line | Goes to | Name there |
|---|---|---|
| `server_port` | Nowhere. The chart sets 10420 | |
| `mongodb_host`, `mongodb_port`, `mongodb_db_name` | Values file, `mongodbMcp.env` | `MONGODB_HOST`, `MONGODB_PORT`, `MONGODB_DB_NAME` |

Milvus MCP `config.yaml`:

| Line | Goes to | Name there |
|---|---|---|
| `server_port` | Nowhere. The chart sets 10422 | |
| `milvus.host`, `.port` | Nowhere. The chart points the MCP server at the Milvus pod of the same environment | |
| `milvus.db_name` | Values file, `milvusMcp.env` | `MILVUS_DB_NAME` |
| `milvus.user`, `.password` | Nowhere, as long as both are empty | If they are not empty, tell me. The chart does not pass them yet |
| `feature_extractor.host`, `.port` | Values file, `milvusMcp.env` | `FEATURE_EXTRACTOR_HOST`, `FEATURE_EXTRACTOR_PORT` |
| `object_storage.*` | As for the backend | The chart gives both programs the same bucket and the same two keys |

Two places where I already know the repos disagree with each other, so look closely:

- **The title model.** The last committed backend `config.yaml` names another model and another
  service address for it than the file I read today. I used today's. The server's file decides.
- **The object storage address.** It is `https://s3.ap-northeast-2.samsungspc.com` in today's
  files and `https://gage.ap-northeast-2.samsungspc.com` in older ones. I used the first.

If the Milvus MCP server on your server uses other object storage keys than the backend, tell
me. The chart assumes they are the same, as they are in the repos.

### Check 7. Two things the database needs

1. **A kind of disk called `nfs-csi`.** In the Kubernetes Dashboard, open "Storage Classes" in
   the left menu (under "Cluster").
   **You should see:** a line named `nfs-csi`. The defect agent's databases use it. If the name
   is spelled differently in the list, tell me the list. It is one line in the chart.
2. **A command line inside a pod.** The first admin is put into the database from inside the
   database's pod (C5, D5). In the Dashboard, namespace `dice-stage`, "Pods", click any pod.
   **You should see:** a button "Exec into pod" at the top right. Press it. A black box with a
   prompt appears. Type nothing and close it again.

If there is no such button, look in Argo CD: click a pod there and look for a tab `TERMINAL`.
If neither exists, tell me before you start. There is another way to do C5 and D5, but it is
not written here.

### Check 8. The Milvus on the server, and the address of a node

Added on 2026-11-29, for Milvus and for the doors. Three small things.

1. **How much memory and disk today's Milvus uses.**

   The memory you measured on 2026-11-30 with `sudo docker stats --no-stream`:

   | Container | Memory in use | The chart keeps free | The chart allows at most |
   |---|---|---|---|
   | `milvus-standalone` | 12.69 GiB | 12 GiB | 24 GiB |
   | `milvus-minio` | 1.3 GiB | 1 GiB | 4 GiB |
   | `milvus-etcd` | 100 MiB | 256 MiB | 1 GiB |
   | `attu` | 163 MiB | 256 MiB | 512 MiB |

   Milvus and MinIO were allowed too little before (8 GiB and 2 GiB) and are raised.
   The defect agent already runs pods with 16 GiB kept free and 24 GiB allowed in both
   namespaces, so numbers of this size are nothing new for the cluster.

   The disk is still missing. On the server `10.240.35.180`, paste this one line:

   ```bash
   sudo sh -c 'docker inspect milvus-standalone milvus-etcd milvus-minio --format "{{range .Mounts}}{{println .Source}}{{end}}" | grep . | xargs du -sh'
   ```

   It looks up the folders on the server where the three containers keep their data, and
   prints the size of each one. On a big folder it can take a minute or two.

   **You should see:** three lines or a few more, each with a size and a folder, for example
   `23G  /home/cosmo/.../volumes/minio`.

   **Tell me:** those lines. The chart starts with disks of 20 GB (Milvus), 5 GB (etcd) and
   50 GB (MinIO). If a folder is bigger than its disk, I raise the number. That has to happen
   before the first Sync (C3). Parts A and B do not wait for it.

2. **The IP address of a node.** This guide writes it as `NODE-IP`. It is the first half of
   every door address. Take it from a node that runs the defect agent. Such a node is
   certainly a working machine of the cluster.

   1. In the Kubernetes Dashboard, set the namespace selector to `dice` and open "Pods".
   2. Click a pod whose name starts with `defect-studio`.
   3. On its page, click the link in the line "Node".
   4. **You should see:** a line "InternalIP" with an address that looks like `10.x.x.x`.
      Write it down. That is your `NODE-IP`. Use it everywhere in this guide: for all three
      doors, on stage and in production.

   The defect agent has several pods, and they may sit on different nodes. Any one of them
   will do.

   Picking a node only decides which entrance you use from your PC. It does not decide where
   the data agent runs. Kubernetes places the data agent's pods itself, possibly on other
   nodes, and the door still leads to them. The defect agent is not affected either.

   The left menu also has "Nodes" (under "Cluster"), which lists every node of the cluster.
   Every node shows a different InternalIP. That is expected, and there is no "right" one to
   find. Every one of them works as `NODE-IP`.

   Why any of them works: the cluster is like one building with several entrances. Each node
   is an entrance with a street address of its own. A door number, for example 31432, is
   opened at every entrance at once, and every entrance leads to the same Postgres, also
   when the Postgres pod runs on another node. If the first node's InternalIP is `10.1.1.1`
   and the second one's is `10.1.1.2`, then `10.1.1.1:31432` and `10.1.1.2:31432` end in the
   same database.

   The node does not tell stage and production apart. The door number does: numbers that
   start with 31 are stage, numbers that start with 30 are production.

   If the node you picked is ever switched off or replaced, use the InternalIP of another
   node. Nothing else changes.

3. **Does a door of this kind reach your PC at all?** The cluster most likely has one
   already. In the Dashboard, set the namespace selector to "All namespaces" and open
   "Services". Look for a line whose type is `NodePort` or `LoadBalancer`, for example
   `istio-ingressgateway` in namespace `istio-system`. Among its ports there is a number
   between 30000 and 32767. From your PC, in PowerShell, with that number:

   ```powershell
   Test-NetConnection NODE-IP -Port THE-NUMBER
   ```

   **You should see:** `TcpTestSucceeded : True`. Then doors work between your PC and the
   cluster.

   If you find no such line, skip this step. C6 is then the first test. If the answer is
   `False`, tell me before Part C. Attu and pgAdmin then need another way in. Everything else
   in this guide is not affected.

---

## Part A: build the four images and push them

All of Part A happens on the server `10.240.35.180`. The running containers are not touched.

The three Python images are built in a new, clean folder, not in the folders you use today.
The reason: today's folders contain the real `config.yaml` and the log files, and both would
end up inside an image that many people can download.

### How to paste the commands

Each line in a grey box is one command. The terminal runs the lines from top to bottom, one
after the other. You may paste several lines at once. The terminal still runs them one by
one. Press Enter once after pasting, so that the last line runs too.

**Do not paste a whole step at once.** A2 to A5 are cut into pieces for this reason. Paste
one piece, wait until the prompt (`cosmo@data11:~$`) is back, compare with "You should see",
and only then paste the next piece. The terminal does not stop when a line fails. With
everything pasted at once, a failed check would be followed by the build and the push anyway.

Four more things to know:

- **Stay in the same terminal window for all pieces of one step.** A line like `REG=...` or
  `TAG=...` stores a value under a name, and later lines use it as `$REG` or `$TAG`. The
  values live only in that window. If the window was closed or the connection was lost,
  start the step again with its piece 1. Nothing is damaged by doing a piece twice.
- **A line with `sudo` may ask for the password** of the user `cosmo`. Nothing is shown
  while you type it. Lines pasted after a password question can get lost, so every `sudo`
  line here is the last line of its piece. Wherever else in this guide a box has several
  `sudo` lines, paste them one line at a time.
- **An empty line does nothing**, and text after a `#` is a note for you. The terminal
  ignores both.
- **The box in A1 that starts with `cat >` and ends with `EOF` is the exception.** It writes
  a file, and its lines belong together. Paste it whole.

### A1. Prepare

The registry login from Check 1 is remembered on the server, so there is nothing to log in
to again. If a push later answers `unauthorized`, repeat the line of Check 1.

```bash
ls -d /home/cosmo/projects/*/*/.git
```

This line shows where the four code folders are. You ran it on 2026-11-30. These are
the four, and they are the folders the `SRC=` lines of A2, A3 and A4 and the `cd` line of A5
already use:

```
/home/cosmo/projects/data-agent-backend/cosmo-data-agent-backend
/home/cosmo/projects/mongodb-mcp-server/cosmo-mongodb-mcp-server
/home/cosmo/projects/milvus-mcp-server/cosmo-milvus-mcp-server
/home/cosmo/projects/data-agent-frontend/cosmo-data-agent-frontend
```

The list on the server has three more folders with similar names: `da-backend`, `da-frontend`
and `COSMO/cosmo-data-backend`. They are other projects. Nothing in this guide uses them.

Now write the list of things that must stay out of the images. Paste the whole block:

```bash
mkdir -p ~/k8s-images
cat > ~/k8s-images/dockerignore <<'EOF'
**/.git
**/__pycache__
**/logs
**/tests
**/docs
*/temp
*/deploy
*/config.yaml
*/DEPLOY*
*/ARGOCD*
# Only in the copy on the development PC. A guard, in case they ever arrive.
*/defect-studio-backend-service
*/defect-studio-train-service
*/mvp-vision-ai-platform
*/argocd-application-repository
EOF
```

`*/config.yaml` is the important line. The code folder has a `config.yaml` of its own, and it
has held real keys. This line keeps it out. The image gets a one-line `config.yaml` instead.

**Why the last four lines name folders of the defect agent and of DICE.** The company's
backend repo does not have these folders, so today these lines do nothing. A line that
matches no folder is skipped without a message. They are there for one case:

- The `Dockerfile` copies the whole code folder into the image
  (`COPY ./cosmo-data-agent-backend ...`), and A2 fills that folder with `git clone`, which
  takes everything that is committed.
- In the copy of the backend repo on the development PC, these four folders lie inside the
  code folder and are committed to Git (since 2026-11-19, about 560 files). They are
  reference material: the defect agent's code and deployment files, and the DICE chart.
- If they ever travel to the company repo together with a code change, they would be packed
  into the data agent image without anyone noticing, and everyone who can use the registry
  could download them. The four lines prevent that.

The two lines above them, `*/DEPLOY*` and `*/ARGOCD*`, are the same kind of guard for the
notes files of that PC. The line that starts with `#` is a comment. Docker does not read it.

### A2. Backend

The backend image has to be built from code that knows the database password setting. I added
it on this PC on 2026-11-26, in four files:

```
common/config.py
data_agent/infra/postgresql_client.py
tests/common/test_config.py
tests/infra/test_postgresql_client.py
```

Before you build: commit these four files, bring them to the company repo the way you
normally do, and run `git pull` in the backend code folder on the server. Pulling does not
touch the running container. Piece 2 below checks that the change has arrived.

Five pieces. Paste one, wait for the prompt, compare, then paste the next
([How to paste the commands](#how-to-paste-the-commands)).

**Piece 1 of 5: which code goes into the image.**

```bash
REG=dice-docker-local.bart.sec.samsung.net
SRC=/home/cosmo/projects/data-agent-backend/cosmo-data-agent-backend
git -C $SRC status --short
git -C $SRC log -1 --oneline
```

The first two lines store the registry address and the code folder under the names `REG` and
`SRC`. They print nothing. The third line lists files in the code folder that differ from
what is committed. The fourth prints the last commit.

**You should see:** one line with a short code and a commit message, for example
`7561e6b admin endpoints`. That is the version that goes into the image.

If more lines appear above it, they come from the third line:

| Line starts with | Meaning | What to do |
|---|---|---|
| ` M` and names a code file | That file was changed on the server and the change is not committed. Piece 2 copies committed code only, so the change would be missing from the image | Commit and push it first, the way you normally do, then start A2 again |
| ` M` and names `config.yaml` | The settings file of the server | Nothing. It stays out of the image anyway. Do not commit it: it can hold keys |
| `??` | A file Git does not know, for example a log folder | Nothing. It is not copied either. Only if it is code the program needs, commit it first |

**Piece 2 of 5: a clean copy of the code, in a new folder.**

```bash
mkdir -p ~/k8s-images/backend
cd ~/k8s-images/backend
rm -rf ~/k8s-images/backend/cosmo-data-agent-backend
git clone -q $SRC cosmo-data-agent-backend
cp $(dirname $SRC)/Dockerfile Dockerfile
cp ~/k8s-images/dockerignore .dockerignore
echo "server_port: 18080" > config.yaml
pwd
ls -a
grep -q POSTGRESQL_DB_PASSWORD cosmo-data-agent-backend/common/config.py && echo "password setting: present" || echo "password setting: MISSING, stop here"
```

What the lines do:

- `mkdir` and `cd` make the work folder and go into it.
- `rm -rf` removes the copy of an earlier build, if there is one. It names the work folder in
  full, so it cannot touch the real code folder.
- `git clone` makes a clean copy of exactly the committed version.
- `cp $(dirname $SRC)/Dockerfile` takes the `Dockerfile` you build with today. It lies beside
  the code folder. The file is used unchanged.
- `echo ... > config.yaml` writes the one-line settings file that goes into the image.
- `pwd`, `ls -a` and the last line only print, so that you can check.

**You should see** three things at the end:

- `/home/cosmo/k8s-images/backend`
- A list with four names besides `.` and `..`: `.dockerignore`, `Dockerfile`, `config.yaml`
  and `cosmo-data-agent-backend`.
- `password setting: present`. If it says `MISSING`, the code change is not in the server's
  code folder yet. Stop, bring it there, and start A2 again. An image without it cannot log
  in to the new database.

If a `cp` line answers `No such file or directory`, stop and send me that line.

**Piece 3 of 5: build the image.**

```bash
TAG=$(date +%Y.%m.%d)-$(git -C cosmo-data-agent-backend rev-parse --short HEAD)
echo "backend tag: $TAG"
sudo docker build -t $REG/cosmo-data-agent-backend:$TAG .
```

`TAG` becomes today's date and the commit, for example `2026.11.30-7561e6b`. The second line
prints it. The third line asks for the password and builds. That takes a few minutes.

**You should see:** the tag, then many lines from the build, no line with `ERROR`, and the
prompt again.

**Piece 4 of 5: look into the image.**

```bash
sudo docker run --rm $REG/cosmo-data-agent-backend:$TAG cat config.yaml
```

**You should see:** exactly one line, `server_port: 18080`. If it prints more, the real
`config.yaml` got into the image. Do not go on to piece 5. Check that piece 2 listed
`.dockerignore`, and build again.

**Piece 5 of 5: push the image to the registry.**

```bash
sudo docker push $REG/cosmo-data-agent-backend:$TAG && echo "pushed, backend tag: $TAG"
```

**You should see:** a line containing `digest: sha256:`, and then `pushed, backend tag:` with
the tag. **Write the tag down.**

If the push answers `denied` or `unauthorized`, the last line does not appear. Your account
may not write to the registry. See Check 1.

### A3. MongoDB MCP server

The same five pieces, with the names of this program.

**Piece 1 of 5.**

```bash
REG=dice-docker-local.bart.sec.samsung.net
SRC=/home/cosmo/projects/mongodb-mcp-server/cosmo-mongodb-mcp-server
git -C $SRC status --short
git -C $SRC log -1 --oneline
```

**You should see:** one line, the last commit. For other lines, see the table in A2.

**Piece 2 of 5.**

```bash
mkdir -p ~/k8s-images/mongodb-mcp
cd ~/k8s-images/mongodb-mcp
rm -rf ~/k8s-images/mongodb-mcp/cosmo-mongodb-mcp-server
git clone -q $SRC cosmo-mongodb-mcp-server
cp $(dirname $SRC)/Dockerfile Dockerfile
cp ~/k8s-images/dockerignore .dockerignore
echo "server_port: 10420" > config.yaml
pwd
ls -a
```

**You should see:** `/home/cosmo/k8s-images/mongodb-mcp`, and a list with `.dockerignore`,
`Dockerfile`, `config.yaml` and `cosmo-mongodb-mcp-server`.

**Piece 3 of 5.**

```bash
TAG=$(date +%Y.%m.%d)-$(git -C cosmo-mongodb-mcp-server rev-parse --short HEAD)
echo "mongodb-mcp tag: $TAG"
sudo docker build -t $REG/cosmo-mongodb-mcp-server:$TAG .
```

**You should see:** the tag, the build without `ERROR`, and the prompt again.

**Piece 4 of 5.**

```bash
sudo docker run --rm $REG/cosmo-mongodb-mcp-server:$TAG cat config.yaml
```

**You should see:** exactly one line, `server_port: 10420`.

**Piece 5 of 5.**

```bash
sudo docker push $REG/cosmo-mongodb-mcp-server:$TAG && echo "pushed, mongodb-mcp tag: $TAG"
```

**You should see:** `digest: sha256:`, then `pushed, mongodb-mcp tag:` with the tag.
**Write the tag down.**

### A4. Milvus MCP server

The same five pieces again.

**Piece 1 of 5.**

```bash
REG=dice-docker-local.bart.sec.samsung.net
SRC=/home/cosmo/projects/milvus-mcp-server/cosmo-milvus-mcp-server
git -C $SRC status --short
git -C $SRC log -1 --oneline
```

**You should see:** one line, the last commit. For other lines, see the table in A2.

**Piece 2 of 5.**

```bash
mkdir -p ~/k8s-images/milvus-mcp
cd ~/k8s-images/milvus-mcp
rm -rf ~/k8s-images/milvus-mcp/cosmo-milvus-mcp-server
git clone -q $SRC cosmo-milvus-mcp-server
cp $(dirname $SRC)/Dockerfile Dockerfile
cp ~/k8s-images/dockerignore .dockerignore
echo "server_port: 10422" > config.yaml
pwd
ls -a
```

**You should see:** `/home/cosmo/k8s-images/milvus-mcp`, and a list with `.dockerignore`,
`Dockerfile`, `config.yaml` and `cosmo-milvus-mcp-server`.

**Piece 3 of 5.**

```bash
TAG=$(date +%Y.%m.%d)-$(git -C cosmo-milvus-mcp-server rev-parse --short HEAD)
echo "milvus-mcp tag: $TAG"
sudo docker build -t $REG/cosmo-milvus-mcp-server:$TAG .
```

**You should see:** the tag, the build without `ERROR`, and the prompt again.

**Piece 4 of 5.**

```bash
sudo docker run --rm $REG/cosmo-milvus-mcp-server:$TAG cat config.yaml
```

**You should see:** exactly one line, `server_port: 10422`.

**Piece 5 of 5.**

```bash
sudo docker push $REG/cosmo-milvus-mcp-server:$TAG && echo "pushed, milvus-mcp tag: $TAG"
```

**You should see:** `digest: sha256:`, then `pushed, milvus-mcp tag:` with the tag.
**Write the tag down.**

### A5. Frontend

The frontend image holds no keys, and its `Dockerfile` is inside its code folder. So it is built
where you build it today, in four pieces. The `Dockerfile` is used unchanged.

You showed me the server's `Dockerfile` and `run_data_agent_frontend.sh` on 2026-11-30. Three
of their lines matter for the cluster, and all three fit:

| Line in the `Dockerfile` | What it means here |
|---|---|
| `ARG NEXT_PUBLIC_BASE_PATH="/data-agent"` | A plain build is made for the path `/data-agent`. Stage and production both use that path, so one image serves both |
| `ENV PORT=13080` | The port the chart expects |
| `ENV BACKEND_ORIGIN=http://10.240.35.173:18080` | Only a spare address inside the image, for the case that nobody sets one. Your run script sets another one when it starts the container (`-e BACKEND_ORIGIN=http://data_agent_backend:18080`). The chart does the same for the pod: it sets the backend pod of the same environment, `http://data-agent-backend.<namespace>.svc.cluster.local:18080`. The frontend reads the address on every request, so the one that is set wins |

**Piece 1 of 4: go into the code folder and look at the version.**

```bash
cd /home/cosmo/projects/data-agent-frontend/cosmo-data-agent-frontend
REG=dice-docker-local.bart.sec.samsung.net
git status --short
git log -1 --oneline
```

**You should see:** one line, the last commit.

This build uses the folder as it is. Lines above the commit that start with ` M` are changed
files that are not committed. They do go into the image, but Git does not know them, so
commit them when you can.

**Piece 2 of 4: build the image.**

```bash
TAG=$(date +%Y.%m.%d)-$(git rev-parse --short HEAD)
echo "frontend tag: $TAG"
sudo docker build -t $REG/cosmo-data-agent-frontend:$TAG .
```

Do not add `--build-arg`. A plain build is made for the path `/data-agent`, and both stage and
production use that path. One image serves both.

**You should see:** the tag, the build without `ERROR`, and the prompt again.

**Piece 3 of 4: look into the image.**

```bash
sudo docker run --rm $REG/cosmo-data-agent-frontend:$TAG ls -a
```

It lists the files of the program inside the image and starts nothing.

**You should see:** a short list that contains `server.js`, and no line `.env`.

A `.env` in the list means that the code folder on the server has no `.dockerignore` file, so
the local settings file was packed in. It holds an address and no key, and the address set by
the chart still wins. Tell me before piece 4 anyway, so that the image is clean.

**Piece 4 of 4: push the image.**

```bash
sudo docker push $REG/cosmo-data-agent-frontend:$TAG && echo "pushed, frontend tag: $TAG"
```

**You should see:** `digest: sha256:`, then `pushed, frontend tag:` with the tag.
**Write the tag down.**

### A6. The four tags

You now have four tags. They can differ from each other, because each repo has its own commit.

| Image | Tag |
|---|---|
| `cosmo-data-agent-backend` | `2026.12.02-381ad3b` |
| `cosmo-data-agent-frontend` | `2026.12.02-2fa7b86` |
| `cosmo-mongodb-mcp-server` | `2026.12.02-eb4632d` |
| `cosmo-milvus-mcp-server` | `2026.12.02-6e0f676` |

These are the tags of your pushes of 2026-12-02. After a new build, write the new tag here.

One rule: a tag is never reused for other content. A new commit gives a new tag by itself. That
is what makes "go back to the previous version" reliable.

---

## Part B: put the deployment files on branch `master`

The deployment files of all four programs and of the database live in the backend repo, in one
folder: `deploy/argocd/`. No new repo is created, and nothing is added to the defect agent's repo.

**The one rule.** Argo CD reads the folder `deploy/argocd/` on branch `master` of the backend
repo, and nothing else.

- A change to a tag or a setting counts only when it is on `master`. On any other branch it does
  nothing in the cluster.
- Change the files in `deploy/argocd/` on `master` only, never on a working branch. Two versions
  of the same file are what makes a later merge into `master` complain.
- The rest of the repo does not matter to Argo CD. Pushing code changes nothing in the cluster.
  Code reaches the cluster only as an image (Part A) whose tag you write into a values file.

The easiest way to change a file on `master` needs no Git commands: on the repo's web page,
select branch `master`, open the file, press the pencil symbol, change the line, and press
"Commit changes". Your working branch on your PC is not involved. D2, D8 and every later
deploy use this.

### B1. Fill in three things

In the folder `deploy/argocd/`:

1. **The repo address.** Done. The owner of the backend repo on the company GitHub is
   `GT8-AutomationVision`, the same as for the defect agent's repo. The `repoURL` line of
   `deploy/argocd/applications/data-agent-stage.yaml` and
   `deploy/argocd/applications/data-agent-prod.yaml` holds the address
   `https://github.sec.samsung.net/GT8-AutomationVision/cosmo-data-agent-backend.git`. It is
   needed again in B3 and B4, and has to be spelled exactly the same there.
2. **The four tags.** In `deploy/argocd/environments/stage/data-agent.yaml`, put the tags from
   A6 into the four lines that say `tag: ""`. Keep the quotes: `tag: "2026.11.26-7561e6b"`.
   Each tag belongs to its own block: `backend:`, `frontend:`, `mongodbMcp:`, `milvusMcp:`.
3. **Lines that differ from the server** (Check 6). Correct them in both files under
   `deploy/argocd/environments/`, so that production is not forgotten. Keep every value in
   quotes, also numbers: `POSTGRESQL_DB_PORT: "5432"`.

The plan was to leave the four `tag: ""` lines of
`deploy/argocd/environments/production/data-agent.yaml` empty until D2. On 2026-12-02 you
filled them in already, with the same four tags as stage. That starts nothing: production
exists only after D3, and changes only when you press Sync.

### B2. Bring the folder to branch `master`

The folder has to arrive on branch `master` of the backend repo on the company GitHub. If you
normally bring changes to `master` by merging your working branch or through a pull request, do
it that way. What counts is the result. Done directly, in a copy of the company repo, it is:

```bash
git checkout master
git pull origin master
# copy the folder deploy/argocd into the repo here, if it is not there yet
git add deploy/argocd
git status                # should list fourteen new files, all under deploy/argocd/
git commit -m "Add Argo CD deployment files for the data agent"
git push origin master
git checkout -            # back to the branch you were on
```

**You should see:** on the repo's web page, with branch `master` selected, this folder:

```
deploy/argocd/
    applications/
        data-agent-stage.yaml
        data-agent-prod.yaml
    charts/
        data-agent/
            Chart.yaml
            values.yaml
            templates/
                backend.yaml
                frontend.yaml
                mongodb-mcp.yaml
                milvus-mcp.yaml
                postgres.yaml
                milvus.yaml
                external-access.yaml
                virtualservice.yaml
    environments/
        stage/
            data-agent.yaml
        production/
            data-agent.yaml
```

| Folder inside `deploy/argocd/` | What it is | Who reads it |
|---|---|---|
| `charts/` | The chart: what runs. The same for stage and production | Argo CD |
| `environments/` | The settings of each environment: tags, addresses, database | Argo CD |
| `applications/` | The text of the two Argo CD Applications | Only you. You paste it into Argo CD in C2 and D3. It is kept in the repo so that it is not lost |

If the company repo has no branch `master`, or `master` is not yours to change: use another branch
that keeps its name (not one with a date in it), put the folder there, and write that branch's
name instead of `master` in the `targetRevision` line of both Application files. Everything this
guide says about `master` then applies to that branch.

### B3. Let Argo CD read the backend repo

Argo CD has to be able to download the repo. For a repo that is not public it needs a key.

First try without one. Argo CD may already hold a key that fits every repo of your
organization.

1. In Argo CD, open "Settings" in the left bar, then "Repositories", and press `+ CONNECT REPO`.
2. Fill in:

   | Field | Value |
   |---|---|
   | Connection method | `VIA HTTPS` |
   | Type | `git` |
   | Project | Leave empty |
   | Repository URL | The address from B1 |
   | Username, Password | Leave empty for this first try |

3. Press `CONNECT`.

**You should see:** the repo in the list with connection status `Successful`. Then B3 is done.

If Argo CD answers with an error about authentication instead, it has no key for this repo, and
you give it one:

1. On the company GitHub, click your picture at the top right, "Settings", "Developer
   settings", "Personal access tokens", and generate a new token. Name it
   `argocd-cosmo-data-agent`, tick the scope `repo`, and choose the longest lifetime your
   company allows. Copy the token. GitHub shows it only once.
2. Repeat `+ CONNECT REPO` with the same fields, and this time put your GitHub login into
   "Username" and the token into "Password".

**You should see:** connection status `Successful`.

The token is a key. Do not write it into any file. Argo CD stores it itself.

### B4. Let project `dice` accept the repo

An Argo CD project has a list of repos its Applications may come from. The data agent's
Applications are in project `dice` (the reason is in
[Decisions](#decisions-i-made-and-why), point 1), so that list needs the backend repo.

1. In Argo CD: "Settings", "Projects", `dice`.
2. Look at the box "SOURCE REPOSITORIES".
   - If it contains a line `*`, every repo is accepted. Nothing to do.
   - Otherwise press `EDIT` in that box, `ADD SOURCE`, paste the address from B1, and `SAVE`.

**You should see:** your address in the list, and the lines that were there before unchanged.

This is the only change in this guide to something that DICE and the defect agent share. It
adds one line and takes nothing away.

Look at the list once more ten minutes later. If your line is gone, the project itself is kept
in Git somewhere and Argo CD has put the old list back. Tell me in that case. The line then has
to be added in that Git repo instead.

Nothing has changed in the cluster yet. Argo CD can read the backend repo now, but no
Application points to it so far.

---

## Part C: stage

Nobody is interrupted in Part C. Stage is new from top to bottom, including its database and
its Milvus.

### C1. Create the stage Secret

The database password is already decided: the word `cosmoData` (Decisions, point 5). It is
filled in below, in the line `postgres-password`. There is nothing to invent and nothing to
run for it.

What happens with it:

- Postgres takes it as its password when it starts for the first time (C3).
- The backend reads it from the Secret by itself. You do not set it anywhere else.
- You type it once more, into pgAdmin (C6).

The database in the cluster is called `cosmoData` too, the same name as on the server. You
decided that on 2026-12-02. The user is `postgres`.

The other seven values are real keys. They exist already, and the table below says where to
copy each one from.

In the Kubernetes Dashboard:

1. Set the namespace selector at the top to `dice-stage`.
2. Press the `+` button at the top right ("Create new resource"), tab "Create from input".
3. Paste the text below, replace the seven `PASTE...` parts, and press "Upload".

Type the seven real values only into this box in the browser. Do not save the filled-in text
in a file inside a Git folder.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: data-agent-stage-secrets
  namespace: dice-stage
type: Opaque
stringData:
  postgres-password: "cosmoData"
  service-jwt-secret: "PASTE_STAGE_SIGNING_SECRET"
  s3-access-key: "PASTE_OBJECT_STORAGE_ACCESS_KEY"
  s3-secret-key: "PASTE_OBJECT_STORAGE_SECRET_KEY"
  root-model-client-key: "PASTE_ROOT_MODEL_CLIENT_KEY"
  root-model-pass-key: "PASTE_ROOT_MODEL_PASS_KEY"
  title-model-client-key: "PASTE_TITLE_MODEL_CLIENT_KEY"
  title-model-pass-key: "PASTE_TITLE_MODEL_PASS_KEY"
```

Where each value comes from:

| Line | Copy it from |
|---|---|
| `postgres-password` | Nowhere. It is already filled in: `cosmoData` |
| `service-jwt-secret` | Dashboard, namespace `dice-stage`, "Secrets", `dice-stage-runtime`, key `service-jwt`. Press the eye symbol to see the plain text. In your notes it is `DEPLOY.md`, section "3d. dice-stage-runtime". It is a long random text of 64 characters |
| `s3-access-key`, `s3-secret-key` | The backend `config.yaml` from Check 6: `object_storage.access_key` and `object_storage.secret_key` |
| `root-model-client-key`, `root-model-pass-key` | Same file: `root_model_openapi.client_key` and `.pass_key` |
| `title-model-client-key`, `title-model-pass-key` | Same file: `title_model_openapi.client_key` and `.pass_key` |

Four things to get right:

- **Plain text, not base64.** The section is called `stringData`, and Kubernetes encodes the
  values itself. Paste what the eye symbol shows, not the text that ends in `==`.
- **The stage signing secret, not the production one.** Stage DICE signs its passes with a
  different secret than production. With the production secret in this place every stage login
  is refused.
- **Copy a value completely.** If a pass key starts with a word and a space (for example
  `Bearer ...`), the word belongs to the value. If a value contains a double quote, put the
  value in single quotes instead.
- **The database password is fixed at the first start.** Postgres writes it into its data when
  it starts on the empty disk. Changing the line in the Secret afterwards does not change the
  password inside the database, and the backend is then refused. How to change it properly is
  in [Later](#later-a-new-version-a-changed-setting-going-back).

**You should see:** `data-agent-stage-secrets` in the list of Secrets of `dice-stage`, with
eight entries.

Milvus needs no entry in the Secret. It has no password (Decisions, point 10).

To correct one of the other seven values later: delete the Secret, create it again from this
text with the **same** database password, and restart the pods. Editing a Secret in place shows
the base64 form, which is easy to get wrong.

### C2. Create the Argo CD Application

In Argo CD:

1. Open "Applications" and press `+ NEW APP`.
2. Press `EDIT AS YAML` at the top right.
3. Replace everything in the box with the content of `deploy/argocd/applications/data-agent-stage.yaml`. It
   is the text below.
4. Press `SAVE`, then `CREATE`.

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: data-agent-stage
  namespace: argocd
  finalizers:
    - resources-finalizer.argocd.argoproj.io
spec:
  project: dice
  source:
    repoURL: https://github.sec.samsung.net/GT8-AutomationVision/cosmo-data-agent-backend.git
    targetRevision: master
    path: deploy/argocd/charts/data-agent
    helm:
      releaseName: data-agent
      valueFiles:
        - ../../environments/stage/data-agent.yaml
  destination:
    server: https://kubernetes.default.svc
    namespace: dice-stage
  syncPolicy:
    syncOptions:
      - CreateNamespace=false
```

It has the same shape as the defect agent's stage Application. Different are the repo, the
name, the chart path, the release name and the values file. Unlike that one, it has no
automatic sync.

**You should see:** a new tile `data-agent-stage` with `Missing` and `OutOfSync`. That is
correct. Nothing is running yet: creating the Application only tells Argo CD where to look.

Click the tile. The picture shows 25 objects that Argo CD *would* create:

- nine Deployments: the four programs, Postgres, and the four parts of Milvus
  (`data-agent-milvus`, `data-agent-milvus-etcd`, `data-agent-milvus-minio`,
  `data-agent-attu`),
- eleven Services: eight internal ones, and the three doors, whose names end in `-external`,
- four disk claims (`PersistentVolumeClaim`): one for Postgres and three for Milvus,
- one `VirtualService`.

The `DIFF` button (`APP DIFF` in older versions) shows their full text.
This is the moment where real Helm reads my templates for the first time. If something in them
is wrong, the tile shows an error here, and nothing has been changed.

### C3. Sync

Press `SYNC`, leave everything as offered, press `SYNCHRONIZE`.

**You should see**, within about ten minutes:

- The tile turns to `Synced` and `Healthy`.
- The four disk claims are green. Each has received its disk.
- Under each of the nine Deployments there is one pod, green.
  - The four programs show `2/2` (the program and the Istio sidecar). `1/1` is fine too. It
    means this namespace adds no sidecar.
  - The five data pods (Postgres, Milvus, etcd, MinIO, Attu) show `1/1`. They are deployed
    without the sidecar on purpose.
- The first start takes longer than later ones, because the machine has to download the
  images. The Milvus image is large.

**The backend pod and the Milvus pod may restart two or three times in the first minutes.
That is normal.** The backend starts faster than Postgres, and Milvus starts faster than etcd
and MinIO. Each stops when it does not find what it needs, and is started again until it
does. Wait five minutes before you call it a problem.

Then look at two logs. Click the pod under `data-agent-postgres`, tab `LOGS`, container
`postgres`.

**You should see** this line near the end:

```
database system is ready to accept connections
```

Click the pod under `data-agent-backend`, tab `LOGS`, container `backend`.

**You should see** these three lines among others:

```
Starting DICE Data Agent Backend
Session run locks were reset to idle state: session table is ready
User tables are ready: user_accounts, user_access_log, user_admins
```

The backend has created its tables in the new, empty database.

Milvus needs no look at its log. Its pod turns green only when Milvus itself reports that it
works. It is empty at this point, so questions that need Milvus fail until C7 is done.

If a pod stays red or yellow, go to [If something goes wrong](#if-something-goes-wrong).

### C4. First look in the browser

1. Open `https://stage.gtrai.sec.samsung.net/data-agent/backend/health`.
   **You should see:**
   `{"server_status":"healthy","postgresql_db_status":"healthy","object_storage_status":"healthy"}`.
   This one line proves the gateway, the frontend pod, the backend pod, the new database with
   its password, and the object storage keys.
2. Open `https://stage.gtrai.sec.samsung.net/data-agent`.
   **You should see:** the stage login (Check 4), and after it the data agent page saying
   "Waiting for approval", with your login ID. That is correct. The database is new, so it has
   no admin yet.

### C5. Make yourself the first admin on stage

The database is inside the cluster, so this is done from inside its pod.

Kubernetes Dashboard, namespace `dice-stage`, "Pods", click the pod whose name starts with
`data-agent-postgres`, press "Exec into pod" at the top right, and choose the container
`postgres`. Type this as one line, with your login ID in lower case in place of
`your.loginid`, exactly as the "Waiting for approval" screen shows it:

```sh
psql -U postgres -d cosmoData -c "INSERT INTO user_admins (user_id, added_by) VALUES ('your.loginid', 'bootstrap') ON CONFLICT (user_id) DO NOTHING; SELECT user_id, added_by FROM user_admins;"
```

**You should see:** a small table with one row: your login ID and `bootstrap`. No password is
asked, because the command runs inside the database's own pod.

If it answers that the table `user_admins` does not exist, the backend has not started yet
(C3).

Back in the browser, press "Check again".

**You should see:** the data agent.

### C6. The doors: Attu and pgAdmin from your PC

You need the IP address of a node from Check 8, step 2: the InternalIP of a node that runs
the defect agent. This guide writes it as `NODE-IP`.

**Are the three doors open?** From your PC, in PowerShell:

```powershell
Test-NetConnection NODE-IP -Port 31110
Test-NetConnection NODE-IP -Port 31432
Test-NetConnection NODE-IP -Port 31530
```

**You should see:** `TcpTestSucceeded : True` three times. If not, look at the rows about
doors in [If something goes wrong](#if-something-goes-wrong).

**Attu.** Open `http://NODE-IP:31110` in a browser. It is `http`, not `https`.

**You should see:** the Attu start page with a form. The field for the Milvus address already
contains `data-agent-milvus:19530`. Leave it as it is, leave user and password empty, and
press "Connect". Attu then shows one database, `default`, with no collections. That is
correct: this Milvus is new.

The address in the form is the name of Milvus inside the cluster. It is right, because Attu
itself runs inside the cluster. Do not replace it with the node's IP.

**pgAdmin.** In pgAdmin on your PC, right-click "Servers", then "Register", "Server...".

| Tab | Field | Value |
|---|---|---|
| General | Name | `data-agent stage` |
| Connection | Host name/address | `NODE-IP` |
| Connection | Port | `31432` |
| Connection | Maintenance database | `cosmoData` |
| Connection | Username | `postgres` |
| Connection | Password | `cosmoData` |

Press "Save".

**You should see:** the server opens. Under "Databases", `cosmoData`, "Schemas", `public`,
"Tables" are the tables the backend created, among them `user_admins` with your row from C5.

Through this door pgAdmin has every right on the stage database. What you change or delete
there is changed or deleted.

### C7. Copy the data into the stage Milvus

The stage Milvus is empty. You copy the collections from the Milvus on `10.240.35.180`
yourself, in your own way. This step only gives the address to copy to.

| | Stage Milvus |
|---|---|
| Host | `NODE-IP`, the IP address of a node (Check 8) |
| Port | `31530` |
| Database | `cosmoData` |
| User, password | None. Leave both empty |
| Written as one address | `http://NODE-IP:31530` |

Four things to know:

- **The address exists only after the first Sync (C3)**, and it works from outside the
  cluster: from your PC and from the server `10.240.35.180`. C6 has tested it.
- **The database `cosmoData` does not exist yet.** A new Milvus has one database, `default`.
  Create `cosmoData` first, with your copy tool or in Attu of stage, and put the collections
  into it. The Milvus MCP server looks into `cosmoData` and nowhere else. The name is the
  line `MILVUS_DB_NAME` in the values file.
- **A collection can only be searched when it has its index and is loaded**, as on the
  server. If your copy does not do both, do them in Attu afterwards.
- **A program inside the cluster uses another address** for the same Milvus: host
  `data-agent-milvus.dice-stage.svc.cluster.local`, port `19530`. The door is for everything
  outside the cluster.

**You should see** afterwards, in Attu of stage (`http://NODE-IP:31110`): the database
`cosmoData` with the same collections and the same entity counts as in Attu on the server
(`http://10.240.35.180:25110`).

Until this step is done, rows 4 and 11 of the test in C8 cannot pass. The other rows can.

### C8. Test on stage

| # | Do this | You should see | What it proves |
|---|---|---|---|
| 1 | Ask a short question | An answer | The backend reaches the language model with the keys from the Secret |
| 2 | Look at the chat list after the first answer | The chat has a title | The title model and its keys |
| 3 | Ask something that needs MongoDB, the way you tested on the server | A real answer, not a tool error | Backend, MongoDB MCP pod, MongoDB |
| 4 | After C7: ask something that needs Milvus, for example a search with an image | A real answer | Backend, Milvus MCP pod, the stage Milvus with its copied data, feature extractor |
| 5 | Ask a question with an image, then reload the page | The image is shown again | Object storage, in both directions |
| 6 | Ask the longest realistic question you have | The answer arrives, however long it takes | Nothing on the way cuts long requests |
| 7 | Open the admin page, then the access log | Your visits, with the address of your PC | See the note below |
| 8 | Ask a colleague who is on the stage allow list to open the address | "Waiting for approval" for them, and they appear in your waiting list | The approval flow |
| 9 | In Argo CD, click the three dots on the Deployment `data-agent-backend`, "Restart". Wait for green, then reload the page | Your chats are still there | Chats are in the database, not in the backend pod |
| 10 | The same "Restart" on the Deployment `data-agent-postgres`. Wait until the Postgres pod and the backend pod are green again, then reload the page | Your chats are still there, and you are still an admin | **The disk works.** The database survives the loss of its pod |
| 11 | After C7: the same "Restart" on the three Deployments `data-agent-milvus-etcd`, `data-agent-milvus-minio` and `data-agent-milvus`, one after the other. Wait until all three pods are green again, then look at Attu | The database `cosmoData`, its collections and their entity counts are still there | **The three Milvus disks work** |

Rows 10 and 11 are the most important ones in this table. A database that forgets everything
when its pod is replaced would look fine in every other row. Do not go on to production before
both have passed.

Note for row 7. If the access log shows `127.0.0.6` or an address that is not your PC's, the
rest still works. Tell me what it shows. It concerns one setting, `FORWARDED_ALLOW_IPS`, which
I could only set from Istio's documentation.

When rows 1 to 6 and rows 10 and 11 pass, the four tags in the stage values file are a tested
version, and production can get exactly these.

---

## Part D: production

D1 to D7 interrupt nobody. The switch is D8.

**Production starts with an empty Milvus.** You fill it in D7 with a copy of the server's
data, before anybody is sent to the cluster. Do not do the switch (D8) before D7 is done.
With an empty Milvus every search finds nothing.

**Production starts with an empty Postgres database** as well, and that one is not filled. It
does not use the Postgres on `10.240.35.180`. Know what that means before you go on:

- **Accounts and approvals start again.** After the switch, everyone except you sees "Waiting
  for approval" once, and you approve them on the admin page. You make yourself the first
  admin in D5.
- **The chats people have today are not shown after the switch.** They are not deleted. They
  stay in the Postgres on `10.240.35.180`, untouched.

If people should keep their chats and approvals, the data can be copied into the new database
before the switch. That is not part of this guide. Tell me before D8 if you want it. The
Postgres on the server is version 17 (Check 6) and the one in the cluster is 17 too, so a copy
is possible.

Tell people the time of D8 beforehand, and what the two points above mean for them. An answer
that is being written at that moment is cut.

### D1. Create the production Secret

The production database gets the same password as stage, the word `cosmoData`. It is filled
in below. There is nothing to invent.

Kubernetes Dashboard, namespace selector on `dice`, `+`, "Create from input". Replace the
seven `PASTE...` parts:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: data-agent-prod-secrets
  namespace: dice
type: Opaque
stringData:
  postgres-password: "cosmoData"
  service-jwt-secret: "PASTE_PRODUCTION_SIGNING_SECRET"
  s3-access-key: "PASTE_OBJECT_STORAGE_ACCESS_KEY"
  s3-secret-key: "PASTE_OBJECT_STORAGE_SECRET_KEY"
  root-model-client-key: "PASTE_ROOT_MODEL_CLIENT_KEY"
  root-model-pass-key: "PASTE_ROOT_MODEL_PASS_KEY"
  title-model-client-key: "PASTE_TITLE_MODEL_CLIENT_KEY"
  title-model-pass-key: "PASTE_TITLE_MODEL_PASS_KEY"
```

Seven values are the same as in C1, the database password among them. One differs:

| Line | Copy it from |
|---|---|
| `service-jwt-secret` | The backend `config.yaml` on the server, `auth.service_jwt_secret`. It is the same text as key `service-jwt` of Secret `dice-runtime` in namespace `dice`: the short phrase of 22 characters |

**You should see:** `data-agent-prod-secrets` in the Secrets of `dice`, with eight entries.

As on stage, the database password is fixed at the first start. Do not change that line later.

### D2. Give production the tested tags

This is a change on branch `master` (the rule at the start of
[Part B](#part-b-put-the-deployment-files-on-branch-master)). On the backend repo's web page,
select branch `master`, open `deploy/argocd/environments/production/data-agent.yaml` and press the pencil.

1. Copy the four tags from `deploy/argocd/environments/stage/data-agent.yaml` into the four `tag:` lines.
   On 2026-12-02 the production file already had the tags of A6. Compare the four lines
   with the stage file all the same: if the stage test led to a new build, stage has a newer
   tag, and production has to get that one.
2. Check that the last block still says `enabled: false` under `virtualService:`.

Press "Commit changes". As the message write `data-agent: production tags, forwarding still off`.

### D3. Create the production Application

Argo CD, `+ NEW APP`, `EDIT AS YAML`, paste the content of
`deploy/argocd/applications/data-agent-prod.yaml`, `SAVE`, `CREATE`. It is the text below, with your repo
address in the `repoURL` line:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: data-agent-prod
  namespace: argocd
  finalizers:
    - resources-finalizer.argocd.argoproj.io
spec:
  project: dice
  source:
    repoURL: https://github.sec.samsung.net/GT8-AutomationVision/cosmo-data-agent-backend.git
    targetRevision: master
    path: deploy/argocd/charts/data-agent
    helm:
      releaseName: data-agent
      valueFiles:
        - ../../environments/production/data-agent.yaml
  destination:
    server: https://kubernetes.default.svc
    namespace: dice
  syncPolicy:
    syncOptions:
      - CreateNamespace=false
```

**You should see:** a tile `data-agent-prod`, `Missing` and `OutOfSync`, and inside it 24
objects: nine Deployments, eleven Services (three of them doors) and four disk claims. No
`VirtualService`, because forwarding is off.

### D4. Sync, with forwarding still off

Press `SYNC`, then `SYNCHRONIZE`.

**You should see:** `Synced` and `Healthy`, the four disk claims green, nine green pods, and
in the two logs the same lines as in C3. The backend and Milvus may restart two or three times
at the beginning, as on stage.

People still use the old server. The forwarding rule made by hand is untouched and still points
there. The new pods have their own database and their own Milvus, so they do not disturb the
old containers in any way.

### D5. Check the new pods and make yourself admin

There is no web address for these pods yet, so both steps are made from inside.

**The check.** Kubernetes Dashboard, namespace `dice`, "Pods", click the pod whose name starts
with `data-agent-frontend`, press "Exec into pod" at the top right, choose the container
`frontend`, and type:

```sh
wget -qO- http://127.0.0.1:13080/data-agent/backend/health
```

**You should see:**
`{"server_status":"healthy","postgresql_db_status":"healthy","object_storage_status":"healthy"}`.

Type the address with the numbers `127.0.0.1`, not with the word `localhost`. Both mean "this
same container", but inside this container `localhost` is tried in the newer address form
(IPv6), and the frontend server listens only in the older one (IPv4). With `localhost` the
answer is `can't connect to remote host: Connection refused`, although the pod is fine
(seen 2026-12-03).

This proves that the production frontend pod reaches the production backend pod, and that the
backend reaches the new database and the object storage with the production Secret.

**The first admin.** Same Dashboard, namespace `dice`, the pod whose name starts with
`data-agent-postgres`, "Exec into pod", container `postgres`. One line, with your login ID in
lower case, as Samsung SSO knows it:

```sh
psql -U postgres -d cosmoData -c "INSERT INTO user_admins (user_id, added_by) VALUES ('your.loginid', 'bootstrap') ON CONFLICT (user_id) DO NOTHING; SELECT user_id, added_by FROM user_admins;"
```

**You should see:** a small table with one row: your login ID and `bootstrap`.

Make sure you are in namespace `dice` and not in `dice-stage`. Both have a pod with this name.

### D6. The doors in production

The same as C6, with the production numbers and the production Secret.

```powershell
Test-NetConnection NODE-IP -Port 30110
Test-NetConnection NODE-IP -Port 30432
Test-NetConnection NODE-IP -Port 30530
```

| What | Address | Notes |
|---|---|---|
| Attu | `http://NODE-IP:30110` | The form already contains `data-agent-milvus:19530`. Press "Connect". You see one empty database, `default` |
| pgAdmin | Host `NODE-IP`, port `30432`, database `cosmoData`, user `postgres` | The password is `cosmoData`, as on stage. Name the entry `data-agent production` |

**You should see:** three times `True`, Attu connected to an empty Milvus, and in pgAdmin the
table `user_admins` with your row from D5.

Stage and production look the same in Attu and in pgAdmin, and the database password is the
same too. Only the port number tells them apart: it starts with 31 on stage and with 30 in
production. Look at it before you change or delete anything.

### D7. Copy the data into the production Milvus

The same as C7. You copy the collections yourself, this time to the production Milvus:

| | Production Milvus |
|---|---|
| Host | `NODE-IP`, the IP address of a node (Check 8) |
| Port | `30530` |
| Database | `cosmoData` |
| User, password | None. Leave both empty |
| Written as one address | `http://NODE-IP:30530` |

The four things from C7 hold here too: the address exists only after the Sync of D4, the
database `cosmoData` has to be created first, every collection needs its index and has to be
loaded, and inside the cluster the address is host
`data-agent-milvus.dice.svc.cluster.local`, port `19530`.

Only the port tells stage and production apart: `31530` is stage, `30530` is production.

**You should see** afterwards, in Attu of production (`http://NODE-IP:30110`): the database
`cosmoData` with the same collections and the same entity counts as in Attu on the server
(`http://10.240.35.180:25110`).

Two things about time:

- Vectors that are written into the server's Milvus after the copy are not in the cluster. Do
  the copy close to the switch, or stop the programs that write for that time.
- From the switch on, a program that writes vectors (the feature extractor, for example) has
  to write to `NODE-IP:30530` instead of `10.240.35.180:19530`. What it still writes to the
  server, the data agent does not see.

### D8. The switch

Do this only after D7. Attu of production has to show the copied collections.

**Do not delete the old rule first.** The `VirtualService` `data-agent` and the
`ServiceEntry` `data-agent-server` that you made by hand in namespace `dice` stay where they
are until this step, and through it.

- The `VirtualService` is what sends people to the server `10.240.35.180` today. Without it
  the address answers "404" until the switch is done.
- The rule in the chart has the same name, `data-agent`, on purpose. Step 4 below writes the
  new rule over the old one. One moment people are sent to the server, the next to the
  cluster. There is no moment with two rules or with none.
- The `ServiceEntry` only gives the server a name inside the cluster. It forwards nothing by
  itself, the chart does not touch it, and going back needs it. It is deleted in D10.

1. On branch `master`, in `deploy/argocd/environments/production/data-agent.yaml`, change the one line under
   `virtualService:` from `enabled: false` to `enabled: true`. Do it on the repo's web page
   with the pencil, as in D2. As the commit message write
   `data-agent: send /data-agent to the cluster`.
2. In Argo CD, open `data-agent-prod` and press `REFRESH`.
   **You should see:** the app becomes `OutOfSync`, and one more object appears: a
   `VirtualService` named `data-agent`. Argo CD has found the rule you made by hand under that
   name and sees that it differs from Git.
3. Press `DIFF`.
   **You should see:** the old destination `data-agent.external.local` on one side and the new
   destination `data-agent-frontend.dice.svc.cluster.local` on the other. Lines with labels
   that Argo CD adds for itself may differ too. That is normal. If the two sides differ in the
   host name `dice.gtrai.sec.samsung.net` or in the path `/data-agent`, stop and tell me.
   Stop as well if there is no old side at all and the `VirtualService` is marked `Missing`.
   The rule made by hand then has another name than `data-agent`, and a Sync would put a
   second rule for the same path beside it.
4. Press `SYNC`, then `SYNCHRONIZE`.

From this second, `https://dice.gtrai.sec.samsung.net/data-agent` is served by the cluster.

### D9. Test production

| # | Do this | You should see |
|---|---|---|
| 1 | Open `https://dice.gtrai.sec.samsung.net/data-agent/backend/health` | Three times `healthy` |
| 2 | Open `https://dice.gtrai.sec.samsung.net/data-agent` | The app, after Samsung SSO or a silent login. No "Waiting for approval" for you, because of D5 |
| 3 | Look at the chat list | Empty. The database is new |
| 4 | Ask a question, and one with an image. Reload | Answers, as on stage, and the chat is still there after the reload |
| 5 | Open the admin page | Yourself as admin. Colleagues appear in the waiting list as they open the address. Approve them |
| 6 | On the server: `sudo docker logs --since 5m data_agent_backend` | No new request lines after the switch. The old backend is idle |
| 7 | Ask something that needs Milvus, for example a search with an image | A real answer. It comes from the production Milvus in the cluster |

Row 6 is the proof that people are served by the cluster and not by the server any more.

If "Waiting for approval" shows for yourself in row 2, the ID in D5 is not spelled the way the
screen shows it. Repeat the D5 line with the spelling from the screen.

### D10. Afterwards

- **Leave the four old containers and the Postgres on the server running for a few days.**
  Together they are the way back, and that Postgres holds the old chats.
- **Leave the `ServiceEntry` `data-agent-server` in namespace `dice` in place** for the same
  days. On its own it forwards nothing. Going back needs it.
- When you are sure, stop the four old containers on the server (`sudo docker stop` with the
  four names from `sudo docker ps`) and delete the `ServiceEntry` `data-agent-server` in the
  Dashboard.
- **Leave Milvus on the server running for the same days**, with its Attu. The old containers
  use it, so going back needs it. Nothing in the cluster uses it any more.
- When you stop the old containers for good, the Milvus on the server (`milvus-standalone`,
  `milvus-etcd`, `milvus-minio`, `attu`) can be stopped too. Stop it, do not delete it: its
  folders are the only other copy of the vectors.
- The Postgres on the server is no longer needed by anything in the cluster. Keep it for as
  long as the old chats matter.

### Going back, if production does not work after the switch

The old containers and their database are still running, so going back only means pointing the
rule at the server again.

1. Kubernetes Dashboard, namespace `dice`: delete the `VirtualService` named `data-agent`.
2. `+`, "Create from input": paste the **lower part** of `deploy/prod/routing.yaml` from the
   backend repo, the part below the `---` line that starts with `# Sends the /data-agent
   paths`. Press "Upload".
3. On branch `master`, set `enabled: false` again under `virtualService:` in the production
   values file. This keeps a later Sync from switching again by accident.

After step 2 people are on the server again, with their old chats and their old approvals.
What they wrote in the cluster in between stays in the cluster's database and is not visible
on the server. Argo CD shows `data-agent-prod` as `OutOfSync` until step 3 is done and you
pressed `REFRESH`. Do not press `SYNC` in between.

---

## Later: a new version, a changed setting, going back

Pushing code does not deploy anything. A new version reaches the cluster only through the
steps below. Every change to a values file is made on branch `master` of the backend repo. The
rule and the easiest way (the pencil on the repo's web page) are at the start of
[Part B](#part-b-put-the-deployment-files-on-branch-master).

### A new version of one program

1. Bring the new code to the server: commit it, push it to the company repo the way you
   normally do, and run `git pull` in that program's code folder on the server. Then build
   and push that image with the matching step of Part A: A2 for the backend, A3 for the
   MongoDB MCP server, A4 for the Milvus MCP server, A5 for the frontend. You get a new tag.
   Write it into the table of A6.
2. On branch `master`, put the tag into `deploy/argocd/environments/stage/data-agent.yaml`.
3. Argo CD, `data-agent-stage`: `REFRESH`, look at `DIFF` (only the image line should differ),
   `SYNC`.
4. Test on stage.
5. On branch `master`, put the same tag into `deploy/argocd/environments/production/data-agent.yaml`.
6. Argo CD, `data-agent-prod`: `REFRESH`, `DIFF`, `SYNC`.

This is the same for all four programs. A new frontend image also gets its tag written into
the backend repo, because that is where the values files are.

Only the pod whose tag changed is replaced. A new backend interrupts running answers for about
a minute. A new frontend does not.

### A changed setting

Change the line in the values file on branch `master`, then `REFRESH` and `SYNC`. The pod
restarts with the new value.

### A changed key

For every line of the Secret except the database password: delete the Secret, create it again
with the new value (C1 or D1), and **put the same database password in again**. Then restart
the pods that use it: in Argo CD, three dots on the Deployment, "Restart". The backend and the
Milvus MCP server read these keys. A pod reads the Secret only when it starts, so without the
restart nothing changes.

### Renaming the stage database to cosmoData (one time)

You decided on 2026-12-02 that the Postgres database in the cluster has the same name as on
the server: `cosmoData`. Until then the chart said `data_agent`.

**Production needs nothing by hand.** Its Postgres has not started yet. At its first start
it creates the database under the name that is in the chart.

**Stage needs one step by hand.** Its Postgres started on 2026-12-02 and created
`data_agent`. The name in the chart counts only at the first start on an empty disk, so a
Sync alone does not rename a database that exists. Without the rename the backend asks for
`cosmoData`, does not find it, and does not start.

Three steps, without a long pause in between. Stage does not answer while they run.

1. **The chart.** On branch `master`, in `deploy/argocd/charts/data-agent/values.yaml`,
   under `postgres:`, change the line `database: data_agent` to `database: cosmoData`. Keep
   the two spaces in front. Press "Commit changes". Do not press Sync yet.
2. **The rename.** Kubernetes Dashboard, namespace `dice-stage`, "Pods", the pod whose name
   starts with `data-agent-postgres`, "Exec into pod", container `postgres`. Type this as
   one line:

   ```sh
   psql -U postgres -d postgres -c 'ALTER DATABASE data_agent ALLOW_CONNECTIONS false' -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'data_agent'" -c 'ALTER DATABASE data_agent RENAME TO "cosmoData"' -c 'ALTER DATABASE "cosmoData" ALLOW_CONNECTIONS true'
   ```

   What it does, in this order: it closes the database for new visitors, ends the
   connections that are open (the backend's, and pgAdmin's if it is open), renames the
   database, and opens it again. The tables and their rows stay, your admin row among them.

   **You should see** four answers: `ALTER DATABASE`, a small table with one `t` for every
   connection that was ended, `ALTER DATABASE`, and `ALTER DATABASE` again.

   The double quotes around `cosmoData` matter. Without them Postgres writes the name in
   small letters, `cosmodata`, and the backend does not find it.
3. **Sync.** Argo CD, application `data-agent-stage`, `SYNC`. The Postgres pod and the
   backend pod are started again. The disk stays.

**You should see:** all pods green again after a minute or two, the data agent opens in the
browser, and you are still admin.

Two things afterwards:

- **pgAdmin.** The entry `data-agent stage` still asks for `data_agent` and cannot connect.
  Right-click it, "Disconnect from server" if that is offered, then "Properties...", tab
  "Connection", and write `cosmoData` into "Maintenance database".
- **If you pressed Sync before the rename:** nothing is lost. The backend pod does not get
  green until step 2 is done. Do step 2, and the backend starts by itself at its next try.

I tried the command of step 2 on 2026-12-02 on a Postgres on this PC (version 16, the
cluster has 17), with a connection open on the database. The rename went through, the name
kept its capital D, and the rows were still there. Typing it a second time does no harm: it
answers that `data_agent` does not exist.

### A changed database password

The database keeps its password inside its own data, so there are two places to change, in
this order and without a pause in between:

1. In the Postgres pod ("Exec into pod", container `postgres`), with a new password that
   contains no single quote:

   ```sh
   psql -U postgres -d cosmoData -c "ALTER USER postgres PASSWORD 'the-new-password';"
   ```

   **You should see:** `ALTER ROLE`.
2. Delete the Secret and create it again with the new password in the `postgres-password`
   line.
3. Restart the backend: Argo CD, three dots on the Deployment `data-agent-backend`, "Restart".

Step 1 works without knowing the old password. That also makes it the way out if the password
in the Secret and the one in the database ever disagree.

### Closing or moving a door

The three door numbers are in the values file, under `externalAccess`. On branch `master`,
set a number to `0` to close that door, or to another number between 30000 and 32767 to move
it. Then `REFRESH` and `SYNC`. Nothing inside the cluster notices: the programs use the
internal names.

### Going back to the previous version

Put the previous tag back into the values file on branch `master`, then `REFRESH` and `SYNC`.
The old image is still in the registry, which is why tags are never reused.

### Removing stage completely

Argo CD, `data-agent-stage`, `DELETE`. Everything the Application created is removed, with
four exceptions made on purpose: the disk claim `data-agent-postgres-data` and the three whose
names start with `data-agent-milvus`. They hold the stage data. The Secret
`data-agent-stage-secrets` stays too, because you made it by hand.

To remove those as well, delete them in the Kubernetes Dashboard, namespace `dice-stage`:
"Persistent Volume Claims" and "Secrets". Deleting a claim deletes its data for good.

If you create the Application again without deleting the claim, stage comes back with its old
data, and the database still has its old password. A new Secret then needs that old password.

### Removing production, and the four disks that stay

Argo CD, `data-agent-prod`, `DELETE`. As on stage, everything the Application created is
removed, with four exceptions made on purpose: the chart marks the four disks so that Argo CD
never removes them, even when the Application is deleted. The Secret `data-agent-prod-secrets`
stays too, because you made it by hand.

Before the switch (D8) nobody notices, because people still use the old server. After the
switch, the forwarding rule belongs to this Application and is removed with it, so the data
agent's address stops working for everybody.

The Dashboard's list "Persistent Volumes" shows the disks of the whole cluster. The four appear
there like this (asked 2026-12-03):

```
dice/data-agent-postgres-data
dice/data-agent-milvus-data
dice/data-agent-milvus-etcd-data
dice/data-agent-milvus-minio-data
```

**Can they be deleted?** Yes, after one check.

**Check this first.** Look in Argo CD: is the tile `data-agent-prod` there right now?

- **The tile is gone:** the four are leftovers. Go on to the steps below.
- **The tile is there** (you created the Application again and it is running): do not delete
  them. The names are fixed, so the new Application picked up these same four disks and is
  using them now.

**What you lose.** It depends on how far production has come:

| When | Postgres disk | The three Milvus disks |
|---|---|---|
| Before D5 | Empty tables | Empty |
| After D5 | Empty tables and your admin row | Empty |
| After D7 | The same | The data you copied in |
| After the switch (D8) | Everybody's chats, accounts and approvals | The data, and everything written since |

After the switch, deleting these disks deletes the production data for good, and there is no
backup. Do it only if that is what you want.

The next time you create `data-agent-prod`, four new empty disks are made. Then repeat the
admin line of D5, and the copy of D7.

**How to delete.**

1. Kubernetes Dashboard, namespace selector on `dice`.
2. Open "Persistent Volume Claims". A claim is the order for a disk. The "Persistent Volume" is
   the disk itself.
3. Delete the four claims whose names start with `data-agent-`. Delete them here, not in the
   "Persistent Volumes" list.
4. Look at "Persistent Volumes" a minute later. The four entries should be gone by themselves.

If an entry is still there with status `Released`, delete it in that list. I have not seen how
this cluster's `nfs-csi` disks are set to behave here, so this may or may not happen.

**Two cautions.**

- **Only the ones that start with `dice/`.** Stage has four disks with the same names, shown
  as `dice-stage/data-agent-...`. Those hold the stage data.
- **Keep the Secret `data-agent-prod-secrets`.** The Application needs it when you create it
  again.

**You do not have to delete them.** If you create the Application again with the disks still
there, production simply continues with them: the same data, and the same database password.

---

## If something goes wrong

Where to look first: in Argo CD click the red or yellow object. The tab `EVENTS` says why a pod
does not start. The tab `LOGS` says what the program itself complained about.

| What you see | What it means | What to do |
|---|---|---|
| The tile shows an error with `backend.tag is required` (or `frontend.tag`, `mongodbMcp.tag`, `milvusMcp.tag`) | That `tag: ""` line in the values file is still empty | Fill it in on branch `master` (B1 or D2), then `REFRESH` |
| The tile shows an error about a line and column of a template | A mistake in one of my templates that my own check did not catch | Send me the full message. Nothing was changed in the cluster |
| Creating the Application answers that the repository is "not permitted in project" | Project `dice` does not accept the backend repo yet, or the address is spelled differently there | B4. The address has to be written exactly as in the `repoURL` line |
| Creating the Application answers that the destination is "not permitted in project" | Project `dice` allows less than I concluded from the defect agent | Send me the message |
| The tile shows an error with `authentication required`, `repository not found` or `not accessible` | Argo CD cannot read the backend repo | B3. If it worked before, the access token has run out: connect the repo again with a new token |
| The tile shows an error that the path `deploy/argocd/charts/data-agent` or the values file does not exist | The folder is not on branch `master`, or the sub-folders were not kept when copying | Look at the repo's web page with branch `master` selected and compare with the folder picture in B2 |
| You changed a tag, but after `REFRESH` Argo CD still says `Synced` and `DIFF` is empty | The change is on another branch than `master` | Look at the file on the repo's web page with branch `master` selected. Make the change there |
| A merge into `master` complains about a file under `deploy/argocd/` | The file was also changed on the working branch | Keep the version of `master`. Change these files on `master` only |
| Pod: `ImagePullBackOff` or `ErrImagePull` | The cluster cannot download the image | Compare the tag in the values file with A6, letter by letter. If it is right, the push did not happen, or `regcred` is missing in that namespace |
| The same, but on the pod under `data-agent-postgres` | That image is not one of yours. The company registry did not hand out `postgres:17-alpine` | Send me the line from `EVENTS`. Nothing is lost, the database was never created |
| Pod: `CreateContainerConfigError` | The Secret is missing, has another name, or lacks a key. `EVENTS` names it | Create or correct the Secret (C1, D1). The pod starts by itself within a minute |
| Backend pod: `CrashLoopBackOff`, log ends with `ValidationError` and `Field required` | A setting is missing. The log names it, for example `object_storage` | Add the missing line to `backend.env` in the values file |
| Backend pod restarts two or three times right after the first Sync, then turns green | It started before Postgres was up | Nothing. This is normal |
| Backend pod keeps restarting after five minutes. Log: `Connection refused`, or a name that cannot be found, for `data-agent-postgres` | Postgres is not running | Look at the Postgres pod and the disk claim, and at the next three rows |
| Backend pod keeps restarting. Log: `password authentication failed for user "postgres"` | The password in the Secret is not the one the database was started with. Either the Secret was changed after the first start, or a new Secret met an old disk | See "A changed database password". Run its step 1 with the password that is in the Secret now, then restart the backend. The two then agree again |
| The disk claim `data-agent-postgres-data` stays yellow, and the Postgres pod stays `Pending` | The cluster has no kind of disk called `nfs-csi`, or it cannot hand one out | Check 7, step 1. `EVENTS` on the claim names the reason. The name is one line, `postgres.persistence.storageClass`, which you can set in the values file |
| Postgres pod: `CrashLoopBackOff`. Log mentions `chown`, `Permission denied` or `Operation not permitted` | The disk does not let Postgres set up its folder | Send me the log lines. Nothing is lost, the database was never created |
| Postgres pod log: `superuser password is not specified` | The `postgres-password` line of the Secret is empty | Correct the Secret (C1, D1). The pod starts by itself |
| After restarting the Postgres pod, the chats are gone (C8, row 10) | The data is not on the disk | Stop here and do not go on to production. Tell me what Argo CD shows for the disk claim |
| Pod: `Pending`, `EVENTS` mentions `Insufficient` or `quota` | No machine of the cluster has that much free, or the namespace is not allowed that much. The Milvus pod asks for the most: 12 GiB of memory | Send me the line from `EVENTS`. The number is `resources.requests` for that program in the values file. For Milvus it is `milvus.resources.requests.memory`, and it should not go far below what Milvus really uses |
| Pod restarts now and then, last state `OOMKilled` | It used more memory than its limit | Raise `resources.limits.memory` for that program in the values file |
| Frontend pod never becomes ready, `EVENTS`: the check got 404 | The image was built for another base path | Build the frontend again without `--build-arg` (A5) |
| Sync fails and the message names `headers` in the `VirtualService` | This cluster refuses the cookie removal | Add `removeCookies: false` under `virtualService:` in the values file, push, sync |
| Browser: 503, "no healthy upstream" | The rule exists, but the frontend pod is not ready | Look at the frontend pod in Argo CD |
| Browser: 404 on `/data-agent` | The rule does not exist, or another rule catches the path | Check that the `VirtualService` is green in Argo CD. Then repeat Check 3, step 2 |
| "Could not check your login" | The page reached the login service, but the backend did not answer `/auth/me` | Open `.../data-agent/backend/health`. No reply: look at the backend pod. Reply fine: look at the backend log |
| After login, "You are not logged in" again and again. Backend log: `Rejected service token: InvalidSignatureError` | The signing secret in the Secret is wrong: the production one on stage or the other way round, or the base64 text | Correct `service-jwt-secret` (see "A changed key or password") |
| Stage login answers `{"error":"forbidden"}` | Your ID is not on the simulator's allow list | Check 4 |
| After the stage login you land on the stage home page | The stage login service did not accept the return address | Open the data agent address again. You are logged in by then |
| The agent answers, but tool calls fail | An MCP pod cannot reach MongoDB, Milvus or the feature extractor | Read the log of that MCP pod. Then Check 5. If Check 5 says `True`, tell me: the cluster then needs a `ServiceEntry` for that address, like the defect agent has for its proxy |
| A question always fails after the same time, for example 5 minutes | Something on the way cuts long requests | Note the time and tell me |
| The access log shows `127.0.0.6` or a `10.` address for every visit | The setting `FORWARDED_ALLOW_IPS` does not fit this cluster | Tell me what it shows. Everything else is unaffected |
| `git clone` in Part A: `detected dubious ownership` | The code folder belongs to another Linux user | Run the one `git config` line that the message itself prints, then repeat |
| Sync fails: `provided port is already allocated` | Another program in the cluster already uses that door number | Choose another number between 30000 and 32767 for that door, in the values file under `externalAccess`, on branch `master`. `REFRESH`, `SYNC`. Use the new number wherever this guide names the old one |
| Sync fails: a door number `is not in the valid range` | This cluster allows other door numbers than usual | The message names the allowed range. Choose three numbers inside it |
| Door: `Test-NetConnection` says `False`, although the pod is green | The network between your PC and the cluster's machines does not let that number through, or the IP is not a node's | Try the IP of another node. If every node answers `False`, tell me. Attu and pgAdmin then need another way in. Nothing else is affected |
| Door: `True`, but Attu does not load, or pgAdmin waits and gives up | Something between the door and the pod refuses the visit | Tell me what the browser or pgAdmin says, and whether that pod shows `1/1` or `2/2` |
| pgAdmin: `password authentication failed for user "postgres"` | Not the password this database was started with | The password is `cosmoData`, with a capital D and without a space. If that is refused, look at the entry `postgres-password` of the Secret of that environment (the eye symbol). The database has what was in that line at its first start |
| The pod under `data-agent-milvus-etcd`: `ImagePullBackOff` | Its image comes from `quay-docker-remote.bart.sec.samsung.net`. This cluster has not downloaded from that address before | Copy the image into your own registry. On the server: `sudo docker tag quay-docker-remote.bart.sec.samsung.net/coreos/etcd:v3.5.5 dice-docker-local.bart.sec.samsung.net/coreos-etcd:v3.5.5`, then `sudo docker push dice-docker-local.bart.sec.samsung.net/coreos-etcd:v3.5.5`. In the values file, add under `milvus:` the line `etcd:` and below it `image: dice-docker-local.bart.sec.samsung.net/coreos-etcd`. The same way out works for the Milvus, MinIO and Attu images |
| Milvus pod still restarts after ten minutes | It cannot reach etcd or MinIO, or it has too little memory | Look at the pods `data-agent-milvus-etcd` and `data-agent-milvus-minio` first. If both are green, send me the last lines of the Milvus log. If the pod's last state is `OOMKilled`, raise `milvus.resources.limits.memory` in the values file |
| etcd or MinIO pod: `CrashLoopBackOff`, the log mentions `permission` or the data folder | The disk does not let the program set up its folder | Send me the log lines. Nothing is lost, nothing was stored yet |
| Attu opens, but "Connect" fails | Milvus is not running yet, or the address in the form was changed | The form has to say `data-agent-milvus:19530`. Then look at the Milvus pod |
| A question that needs Milvus fails. Milvus MCP log: `database not found` | The Milvus of this environment has no database `cosmoData`: it is still empty, or the collections were copied into `default` | The copy step (C7, D7). The collections belong into `cosmoData` |
| A question that needs Milvus fails. Milvus MCP log: `collection not loaded` | The collection was copied, but not loaded | In Attu of that environment, load the collection. If it has no index yet, create the index first |

---

## What I could not check from here

This PC has no access to the cluster, the registry, the company GitHub or the server. These
points are conclusions from your files, not observations.

1. **Real Helm has not read the chart.** This PC has no Helm, and running a downloaded copy was
   not permitted. I rendered the templates with a small script of my own that understands the
   constructs this chart uses. All objects came out as valid YAML with the expected content:
   25 for stage and 24 for production. Argo CD uses real Helm in C2, before anything is
   created.
2. **Your right to push to the registry** (Check 1). The login works since 2026-11-30. A
   login proves the account, not the right to write. The four pushes of 2026-12-02 went
   through, so you have that right too. The
   branch and Argo CD's settings you have checked (Check 2): the company's backend repo has
   no `main`, its branch is `master`, and you can change both.
3. **Project `dice`.** That it allows the two namespaces I conclude from `defect-stage` and
   `defect-prod`. Its list of accepted repos I have not seen. I also do not know whether the
   project itself is kept in Git somewhere. If it is, the line added by hand in B4 can
   disappear again. B4 says how to notice.
4. **That pods may connect to the outside addresses:** MongoDB, the feature extractor,
   the model service and the object storage. I conclude it from the defect agent, whose backend
   reaches the model service directly, and from the DICE chart, which has no special objects
   for its outside connections.
5. **That Postgres runs on this cluster's disks the way I set it up.** I took the kind of disk
   from the defect agent's Temporal database, which runs `postgres:16-alpine` on it, and the
   two protection markings on the disk claim from DICE's database. Of the first I have seen
   the settings only, not the templates. The data agent's image is one version newer
   (`17-alpine`, to match the server), and nothing in your files shows that this cluster has
   downloaded that one before. Row 10 of the stage test (C8) is the proof.
6. **The "Exec into pod" button of your Dashboard** (Check 7), which C5 and D5 need.
7. **Who is on the list of the stage login.** That stage has the stand-in login and no SSO
   you have confirmed (2026-11-30), and Check 4 showed its form. Whether your own ID is on
   its allow list shows in step 3 of Check 4, which is still open.
8. **That pods get an Istio sidecar.** The image lists of `defect-prod` and `defect-stage`
   contain the sidecar image, so I expect it. Two settings depend on it: `FORWARDED_ALLOW_IPS`
   and the cookie removal.
9. **Where the `Dockerfile` of each Python program lies on the server.** A2, A3 and A4 expect
   it beside the code folder, as the run scripts suggest. The code folders and the container
   names themselves you have confirmed (A1 and Check 6, 2026-11-30).
10. **The values in the two values files.** Taken from the `config.yaml` files on this PC
    (Check 6).
11. **The memory, CPU and disk numbers.** Starting values, chosen by comparing with the defect
    agent and DICE. The Dashboard shows the real use per pod after a few days. The disk is
    10 GB.
12. **Whether production should use another MongoDB address than today.** I assumed not,
    because today's containers already serve the production address with this one.
13. **That a door is reachable from your PC.** Nothing in your files uses a `NodePort` in this
    cluster. Whether the network lets the numbers 30000 to 32767 through from your PC to the
    nodes, I do not know. Check 8 (step 3) and C6 show it.
14. **That Milvus runs in this cluster the way I set it up.** I took the four images, their
    versions and their settings from your `docker ps` and from Milvus's own docker-compose
    file for that version. I could not start Milvus on this PC. Stage is its first real
    start. Milvus is usually installed on Kubernetes with Milvus's own chart. I did not use
    it, because it fetches its parts from places this cluster may not reach.
15. **That etcd, MinIO and Milvus are content with `nfs-csi` disks.** The defect agent runs
    Postgres, Kafka and RabbitMQ on that kind of disk. For these three programs your files
    have no example. Row 11 of the stage test (C8) is the proof.
16. **That the cluster can download the etcd image.** The other new images come from
    `docker-remote.bart.sec.samsung.net`, which the cluster already uses. etcd comes from
    `quay-docker-remote.bart.sec.samsung.net`, which it has not used. The way out is a row in
    [If something goes wrong](#if-something-goes-wrong).
17. **That the data pods work without the sidecar in this mesh.** By Istio's default, a
    program with a sidecar still reaches a pod without one. A mesh can be set up to refuse
    that. Then the backend cannot reach Postgres, which C3 shows at once. In that case set
    `dataPodsIstioSidecar: true` in the values file, and tell me, because the doors may then
    need something else.
18. **How much disk your Milvus needs, and whether a node has 12 GiB of memory free.** The
    memory numbers come from your measurement on the server (Check 8). The three disk sizes
    are still starting values until Check 8 gives the folder sizes. How much memory the
    cluster's machines have free I have not seen. If it is too little, the Milvus pod stays
    `Pending`, and the row about `Insufficient` in
    [If something goes wrong](#if-something-goes-wrong) says what to do.
19. **The copy of the Milvus data.** You do it yourself (C7, D7). I have not seen how, so I
    cannot say whether indexes and the loaded state come across with it.

What I did check on this PC:

- The chart, with my own script, for stage and for production. Again on 2026-11-29, with
  Milvus and the doors: every Service finds exactly one pod, every pod's disk claim exists,
  no door number is used twice, and switching Milvus or the doors off leaves a valid chart.
- The settings loading of all three Python programs from a one-line file plus environment
  variables.
- The backend's new password setting. The test suite passes (187 tests; one other test fails
  as it did before this change). Against a real local Postgres that demands a password, the
  backend was refused without the password and with a wrong one, and with the right one it
  connected and created all its tables. The password in that test contained `@`, `:`, `/`, a
  space and `%`.
- The database command lines of C5, D5 and "A changed database password", with a real `psql`,
  each one twice.

---

## What is still open after this

1. **The database has no backup.** It is one pod with one disk. A mistake in the data, a
   deleted disk claim or a broken disk cannot be undone. A regular dump of the database to the
   object storage is the first thing I would add. Until then, do not delete the disk claim
   `data-agent-postgres-data`, and take a dump by hand before anything risky.
2. **The old data on `10.240.35.180`.** The chats and approvals from before the switch stay
   there. If they are wanted in the new database, they have to be copied once (Part D says what
   I need for that). If they are not wanted, that Postgres can be stopped once the old
   containers are stopped.
3. **Argo CD may be reading the backend repo with your personal token** (B3, if the first try
   without a key failed). When that token runs out, Argo CD can no longer read the repo. The
   pods keep running, but nothing can be deployed until the repo is connected again. A token
   of a shared team account is the lasting answer.
4. **The two Applications exist in Argo CD because you pasted them.** Their text is kept in the
   backend repo under `deploy/argocd/applications/`, so they can be pasted again. The defect
   agent's Applications are created from yet another repo, `argocd-configuration-repository`,
   which I have not seen. Whether the data agent's belong there too is a question for the
   person who looks after that repo.
5. **Building by hand.** The defect agent's workflow `Publish Backend` builds, pushes and writes
   the tag into the stage values file. The same can be made for the four data agent repos.
   Two things need care then, because the values files are in a code repo. The step that
   writes a tag into the backend repo must not start a new backend build, and the builds of
   the other three repos need permission to write into the backend repo.
   Written on 2026-12-07: `docs/data-agent-github-actions-2026-12-07.md`.
6. **Splitting later.** If one of the MCP servers gets a life of its own, its part of the chart
   can move into its own repo with its own Application. Nothing in this setup prevents that.
7. **Log files.** The Python programs write log files inside their pod. They are lost when the
   pod is replaced. The same lines also go to the pod's log, which is what Argo CD and the
   Dashboard show, and the backend's `/logs` download gives the files of the current pod only.
   If the files have to survive, the pods need a volume.
8. **The old containers and open ports on `10.240.35.180`.** After D10 nothing in the cluster
   needs that server any more.
9. **The production signing secret is still the short guessable phrase.** See
   `docs/data-agent-auth-implementation-2026-11-21.md`, Part 6, item 1. The data agent in the
   cluster trusts it exactly as the one on the server did.
10. **Milvus has no backup either.** The same holds as for Postgres in item 1: three disks, no
    copy. As long as the Milvus on the server is kept, its folders are a second copy of the
    state at the time of D7.
11. **The doors are open to the company network.** Attu and Milvus ask for no password, so
    everyone who knows `NODE-IP:30110` or `NODE-IP:30530` can read and delete the production
    vectors. It is the same on the server today. Two ways to tighten it later: close the
    Milvus door when no program outside the cluster writes any more (one line, see "Closing or
    moving a door"), or give Milvus a user and a password, which also means new settings for
    the Milvus MCP server and for Attu.
12. **Programs that write vectors.** After the switch they have to write to the production
    door, `NODE-IP:30530`. That address depends on one node. If that node is ever replaced,
    the IP of another node works the same way.
13. **The copy of the Milvus data is yours.** This guide gives the address to copy to and
    what has to be there afterwards, not the way to copy.
14. **The database password is a simple word.** `cosmoData` is written in this guide and is
    easy to guess. As long as the door for pgAdmin is open, everyone in the company network
    can get into the stage database and into the production database. Two ways to tighten
    it, each on its own or both together:
    - Close the door while you do not use pgAdmin. It is one line, see "Closing or moving a
      door". The programs in the cluster are not affected, because they do not use the door.
    - Change to a long random password. It is three steps, see "A changed database
      password". `openssl rand -hex 24` on the server prints such a password.

---

## Appendix: every file

The same files are in this repo under `deploy/argocd/`. If a file here and a file there ever
differ, the one in `deploy/argocd/` is the right one.

### `deploy/argocd/charts/data-agent/Chart.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2).

```yaml
apiVersion: v2
name: data-agent
description: COSMO Data Agent - backend (FastAPI), frontend (Next.js), MongoDB MCP server and Milvus MCP server
type: application
version: 0.1.0
appVersion: "1.0.0"
```

### `deploy/argocd/charts/data-agent/values.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2). The defaults. You normally do not edit this file.

```yaml
# Default values for the data-agent chart.
#
# Environment values live in deploy/argocd/environments/<env>/data-agent.yaml
# in this repository and are referenced by the Argo CD Applications
# data-agent-stage and data-agent-prod. A value written there replaces the
# value written here.

namePrefix: data-agent

imagePullPolicy: IfNotPresent
# Lets the cluster download images from dice-docker-local.bart.sec.samsung.net.
imagePullSecrets:
  - regcred

# Kubernetes Secret that holds the keys and passwords. It is created by hand
# in the namespace, it is never in git, and it must exist before the first
# sync. The key names on the right are the names inside that Secret.
secret:
  name: data-agent-secrets
  keys:
    serviceJwtSecret: service-jwt-secret
    s3AccessKey: s3-access-key
    s3SecretKey: s3-secret-key
    rootModelClientKey: root-model-client-key
    rootModelPassKey: root-model-pass-key
    titleModelClientKey: title-model-client-key
    titleModelPassKey: title-model-pass-key
    postgresPassword: postgres-password

# The data agent's own Postgres. One per environment.
postgres:
  image: docker-remote.bart.sec.samsung.net/postgres
  # Version 17, like the Postgres on 10.240.35.180 that the backend runs on
  # today. The defect agent runs 16-alpine on the same kind of disk in this
  # cluster. Choose the version before the first start: another major
  # version cannot open an existing database without moving its data.
  tag: "17-alpine"
  port: 5432
  # Name of the database, and of the user the backend connects as. Both are
  # created, with the password from the Secret, when Postgres starts on an
  # empty disk. Changing these lines later does not change an existing
  # database.
  #
  # cosmoData is the name the backend uses on the server too (config.yaml,
  # postgresql_db.name). Until 2026-12-02 this line said data_agent. A
  # database that was started under the old name is renamed by hand, once.
  # The guide says how.
  database: cosmoData
  user: postgres
  resources:
    requests:
      cpu: 100m
      memory: 256Mi
    limits:
      cpu: "1"
      memory: 1Gi
  # The disk that holds the data. Argo CD never deletes it.
  persistence:
    storageClass: nfs-csi
    size: 10Gi
    accessModes:
      - ReadWriteOnce

# The data agent's own Milvus, with the etcd and the MinIO it needs, and the
# Attu web page. One set per environment. These are the same four programs
# that run on the server 10.240.35.180 today (docker ps there:
# milvus-standalone, milvus-etcd, milvus-minio, attu). Milvus, etcd and Attu
# are in the same versions as there. MinIO is newer, see its block.
#
# A new Milvus is empty. Its data is copied in afterwards.
#
# enabled: false leaves all four out. The Milvus MCP server then needs the
# address of a Milvus elsewhere: MILVUS_HOST and MILVUS_PORT in milvusMcp.env.
milvus:
  enabled: true
  image: docker-remote.bart.sec.samsung.net/milvusdb/milvus
  tag: "v2.4.5"
  port: 19530
  # Milvus answers GET /healthz here.
  healthPort: 9091
  # Memory: the Milvus on 10.240.35.180 used 12.69 GiB with its collections
  # loaded (docker stats, 2026-11-30). The request is what the cluster keeps
  # free for this pod, so it is about that much. The limit is about twice
  # that, because loading a collection and building an index need more for
  # a while. A limit below what the loaded collections need stops Milvus.
  resources:
    requests:
      cpu: 500m
      memory: 12Gi
    limits:
      cpu: "4"
      memory: 24Gi
  # /var/lib/milvus: Milvus's own working files. Argo CD never deletes the
  # three disks of this block.
  persistence:
    storageClass: nfs-csi
    size: 20Gi
    accessModes:
      - ReadWriteOnce

  # etcd keeps the list of collections, fields and indexes.
  etcd:
    image: quay-docker-remote.bart.sec.samsung.net/coreos/etcd
    tag: "v3.5.5"
    port: 2379
    resources:
      requests:
        cpu: 100m
        memory: 256Mi
      limits:
        cpu: "1"
        memory: 1Gi
    persistence:
      storageClass: nfs-csi
      size: 5Gi
      accessModes:
        - ReadWriteOnce

  # MinIO keeps the vectors and the index files. This is the big disk.
  # Milvus and MinIO use the user and password that are built into both
  # images, as on the server. MinIO has no door to outside the cluster.
  #
  # The image is not the server's minio/minio:RELEASE.2023-03-20T20-16-18Z.
  # MinIO took its own images off Docker Hub, so that one cannot be
  # downloaded any more. This is a copy of the last image MinIO published,
  # kept by another Docker Hub account (changed 2026-12-02). Its content on
  # that day: sha256:52dfd5c0bbd38d3219f2058c7af216d9f9a27a994b7b5baad09bbd38866015ff
  #
  # A newer MinIO reads a disk that an older one wrote, not the other way
  # round. Do not put an older tag here once the disk holds data.
  minio:
    image: docker-remote.bart.sec.samsung.net/scnd/minio-mirror
    tag: "RELEASE.2025-09-07T16-13-09Z"
    port: 9000
    # Memory: the MinIO on 10.240.35.180 used 1.3 GiB (docker stats,
    # 2026-11-30). Copying the data in is heavier than a normal day.
    resources:
      requests:
        cpu: 100m
        memory: 1Gi
      limits:
        cpu: "1"
        memory: 4Gi
    persistence:
      storageClass: nfs-csi
      size: 50Gi
      accessModes:
        - ReadWriteOnce

  # Attu: the web page for looking into Milvus. It keeps no data.
  attu:
    image: docker-remote.bart.sec.samsung.net/zilliz/attu
    tag: "v2.6.1"
    port: 3000
    resources:
      requests:
        cpu: 50m
        memory: 256Mi
      limits:
        cpu: 500m
        memory: 512Mi

# Doors from outside the cluster, for example from your PC. A door is one
# port number that is opened on every machine of the cluster, so the address
# is <IP of any cluster machine>:<port>. Allowed numbers: 30000 to 32767, and
# a number can be used only once in the whole cluster. 0 means no door.
#
#   postgres: for pgAdmin. Asks for the database password.
#   attu:     the Attu page in a browser. No password, as on the server.
#   milvus:   Milvus itself, for copying data in and for programs outside
#             the cluster that write vectors. No password, as on the server.
externalAccess:
  postgresNodePort: 0
  attuNodePort: 0
  milvusNodePort: 0

# The pods that hold or show data (Postgres, Milvus, etcd, MinIO, Attu) run
# without the Istio sidecar. A door from outside then reaches the program
# directly, whatever the mesh demands between pods. true puts the sidecar
# back on these five.
dataPodsIstioSidecar: false

backend:
  image: dice-docker-local.bart.sec.samsung.net/cosmo-data-agent-backend
  # REQUIRED: immutable tag (date-commit). Never use a moving tag such as "latest".
  # The image has to be built from code that knows the database password
  # setting (POSTGRESQL_DB_PASSWORD in common/config.py, added 2026-11-26).
  tag: ""
  # Keep one replica and Recreate. When the backend starts it marks every
  # session as "not running" (data_agent/infra/session_lock.py), so a second
  # copy starting next to a working one would release the first one's locks.
  replicas: 1
  strategy: Recreate
  port: 18080
  resources:
    requests:
      cpu: 250m
      memory: 1Gi
    limits:
      cpu: "2"
      memory: 4Gi
  # Plain settings. Each line becomes an environment variable of the backend
  # container (the names are the ones in common/config.py). Write every value
  # in quotes. An empty value is left out.
  #
  # Do not add these here, the chart sets them itself: SERVER_PORT,
  # MONGODB_MCP_HOST, MONGODB_MCP_PORT, MILVUS_MCP_HOST, MILVUS_MCP_PORT,
  # every POSTGRESQL_DB_... value (they point at the Postgres of this same
  # release), and the values that come from the Secret.
  env:
    OBJECT_STORAGE_BUCKET: ""
    OBJECT_STORAGE_ENDPOINT: ""
    ROOT_MODEL_OPENAPI_MODEL: ""
    ROOT_MODEL_OPENAPI_ENDPOINT: ""
    ROOT_MODEL_OPENAPI_MODEL_ID: ""
    TITLE_MODEL_OPENAPI_MODEL: ""
    TITLE_MODEL_OPENAPI_ENDPOINT: ""
    TITLE_MODEL_OPENAPI_MODEL_ID: ""
    AUTH_SERVICE_JWT_ISSUER: "web-auth"
    AUTH_SERVICE_JWT_AUDIENCE: "dice-backend"
    # Lets the backend record the visitor's own address in the access log.
    # 127.0.0.6 is the address the Istio sidecar hands requests over from.
    FORWARDED_ALLOW_IPS: "127.0.0.6"

frontend:
  image: dice-docker-local.bart.sec.samsung.net/cosmo-data-agent-frontend
  # REQUIRED: immutable tag.
  tag: ""
  replicas: 1
  port: 13080
  # The page the health check asks for. It starts with the base path the image
  # was built with (NEXT_PUBLIC_BASE_PATH, /data-agent by default).
  healthPath: /data-agent/chat/new
  resources:
    requests:
      cpu: 100m
      memory: 256Mi
    limits:
      cpu: "1"
      memory: 1Gi

mongodbMcp:
  image: dice-docker-local.bart.sec.samsung.net/cosmo-mongodb-mcp-server
  # REQUIRED: immutable tag.
  tag: ""
  # One replica: the backend keeps an open MCP session with this one process.
  replicas: 1
  port: 10420
  resources:
    requests:
      cpu: 100m
      memory: 256Mi
    limits:
      cpu: "1"
      memory: 1Gi
  # Plain settings (names from the MCP server's common/config.py).
  # SERVER_PORT is set by the chart.
  env:
    MONGODB_HOST: ""
    MONGODB_PORT: "27017"
    MONGODB_DB_NAME: ""

milvusMcp:
  image: dice-docker-local.bart.sec.samsung.net/cosmo-milvus-mcp-server
  # REQUIRED: immutable tag.
  tag: ""
  # One replica: the backend keeps an open MCP session with this one process.
  replicas: 1
  port: 10422
  resources:
    requests:
      cpu: 250m
      memory: 512Mi
    limits:
      cpu: "2"
      memory: 4Gi
  # Plain settings (names from the MCP server's common/config.py).
  # SERVER_PORT and the two object storage keys are set by the chart.
  #
  # MILVUS_HOST and MILVUS_PORT are not written here: with milvus.enabled
  # the chart points this server at the Milvus of the same release. Only
  # with milvus.enabled: false do both lines belong here.
  env:
    MILVUS_DB_NAME: ""
    FEATURE_EXTRACTOR_HOST: ""
    FEATURE_EXTRACTOR_PORT: ""
    OBJECT_STORAGE_BUCKET: ""
    OBJECT_STORAGE_ENDPOINT: ""

virtualService:
  enabled: true
  name: data-agent
  hosts: []
  # platform-gateway (istio-system) serves *.gtrai.sec.samsung.net.
  gateways:
    - istio-system/platform-gateway
  # Must be equal to the base path the frontend image was built with.
  path: /data-agent
  # The DICE login cookie is only sent over https.
  redirectHttpToHttps: true
  # The data agent uses no cookies. Removing them keeps the DICE login cookie
  # out of the data agent containers and their logs.
  removeCookies: true
```

### `deploy/argocd/charts/data-agent/templates/backend.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2).

```yaml
{{- $name := .Values.namePrefix -}}
{{- $ns := .Release.Namespace -}}
{{- $secret := .Values.secret -}}
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ $name }}-backend
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: backend
spec:
  replicas: {{ .Values.backend.replicas }}
  strategy:
    type: {{ .Values.backend.strategy }}
  selector:
    matchLabels:
      app.kubernetes.io/name: data-agent
      app.kubernetes.io/component: backend
  template:
    metadata:
      labels:
        app.kubernetes.io/name: data-agent
        app.kubernetes.io/component: backend
    spec:
      # No automatic <SERVICE>_PORT variables: they can collide with the
      # application's own setting names.
      enableServiceLinks: false
      imagePullSecrets:
        {{- range .Values.imagePullSecrets }}
        - name: {{ . }}
        {{- end }}
      containers:
        - name: backend
          image: "{{ .Values.backend.image }}:{{ required "backend.tag is required" .Values.backend.tag }}"
          imagePullPolicy: {{ .Values.imagePullPolicy }}
          ports:
            - name: http
              containerPort: {{ .Values.backend.port }}
          env:
            - name: SERVER_PORT
              value: {{ .Values.backend.port | quote }}
            # The two MCP servers of this same release.
            - name: MONGODB_MCP_HOST
              value: {{ $name }}-mongodb-mcp.{{ $ns }}.svc.cluster.local
            - name: MONGODB_MCP_PORT
              value: {{ .Values.mongodbMcp.port | quote }}
            - name: MILVUS_MCP_HOST
              value: {{ $name }}-milvus-mcp.{{ $ns }}.svc.cluster.local
            - name: MILVUS_MCP_PORT
              value: {{ .Values.milvusMcp.port | quote }}
            # The Postgres of this same release.
            - name: POSTGRESQL_DB_HOST
              value: {{ $name }}-postgres.{{ $ns }}.svc.cluster.local
            - name: POSTGRESQL_DB_PORT
              value: {{ .Values.postgres.port | quote }}
            - name: POSTGRESQL_DB_NAME
              value: {{ .Values.postgres.database | quote }}
            - name: POSTGRESQL_DB_USER
              value: {{ .Values.postgres.user | quote }}
            - name: POSTGRESQL_DB_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.postgresPassword }}
            {{- range $k, $v := .Values.backend.env }}
            {{- if not (empty $v) }}
            - name: {{ $k }}
              value: {{ $v | toString | quote }}
            {{- end }}
            {{- end }}
            - name: AUTH_SERVICE_JWT_SECRET
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.serviceJwtSecret }}
            - name: OBJECT_STORAGE_ACCESS_KEY
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.s3AccessKey }}
            - name: OBJECT_STORAGE_SECRET_KEY
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.s3SecretKey }}
            - name: ROOT_MODEL_OPENAPI_CLIENT_KEY
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.rootModelClientKey }}
            - name: ROOT_MODEL_OPENAPI_PASS_KEY
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.rootModelPassKey }}
            - name: TITLE_MODEL_OPENAPI_CLIENT_KEY
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.titleModelClientKey }}
            - name: TITLE_MODEL_OPENAPI_PASS_KEY
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.titleModelPassKey }}
          resources:
            {{- toYaml .Values.backend.resources | nindent 12 }}
          # "Is the port open" is the right question here: the backend opens
          # its port only after it has reached the database and created its
          # tables. GET /health is not used, because it asks the database and
          # the object storage on every call and writes log lines each time.
          # If Postgres is not up yet, the backend stops and is started again
          # until it is. A few restarts right after a first sync are normal.
          startupProbe:
            tcpSocket:
              port: http
            periodSeconds: 5
            failureThreshold: 60
          readinessProbe:
            tcpSocket:
              port: http
            periodSeconds: 10
          livenessProbe:
            tcpSocket:
              port: http
            periodSeconds: 30
---
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-backend
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: backend
spec:
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: backend
  ports:
    - name: http
      port: {{ .Values.backend.port }}
      targetPort: http
```

### `deploy/argocd/charts/data-agent/templates/frontend.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2).

```yaml
{{- $name := .Values.namePrefix -}}
{{- $ns := .Release.Namespace -}}
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ $name }}-frontend
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: frontend
spec:
  replicas: {{ .Values.frontend.replicas }}
  selector:
    matchLabels:
      app.kubernetes.io/name: data-agent
      app.kubernetes.io/component: frontend
  template:
    metadata:
      labels:
        app.kubernetes.io/name: data-agent
        app.kubernetes.io/component: frontend
    spec:
      enableServiceLinks: false
      imagePullSecrets:
        {{- range .Values.imagePullSecrets }}
        - name: {{ . }}
        {{- end }}
      containers:
        - name: frontend
          image: "{{ .Values.frontend.image }}:{{ required "frontend.tag is required" .Values.frontend.tag }}"
          imagePullPolicy: {{ .Values.imagePullPolicy }}
          ports:
            - name: http
              containerPort: {{ .Values.frontend.port }}
          env:
            # Next.js listens on the address in HOSTNAME. Kubernetes can set
            # HOSTNAME to the pod's name, so it is fixed here.
            - name: HOSTNAME
              value: "0.0.0.0"
            - name: PORT
              value: {{ .Values.frontend.port | quote }}
            # The backend of this same release. Read by the frontend server
            # only, never by the browser.
            - name: BACKEND_ORIGIN
              value: http://{{ $name }}-backend.{{ $ns }}.svc.cluster.local:{{ .Values.backend.port }}
          resources:
            {{- toYaml .Values.frontend.resources | nindent 12 }}
          # Asks for a real page. An image built without the right base path
          # answers 404 here and never becomes ready.
          startupProbe:
            httpGet:
              path: {{ .Values.frontend.healthPath }}
              port: http
            periodSeconds: 5
            timeoutSeconds: 5
            failureThreshold: 30
          readinessProbe:
            httpGet:
              path: {{ .Values.frontend.healthPath }}
              port: http
            periodSeconds: 10
            timeoutSeconds: 5
          livenessProbe:
            httpGet:
              path: {{ .Values.frontend.healthPath }}
              port: http
            periodSeconds: 30
            timeoutSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-frontend
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: frontend
spec:
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: frontend
  ports:
    - name: http
      port: {{ .Values.frontend.port }}
      targetPort: http
```

### `deploy/argocd/charts/data-agent/templates/mongodb-mcp.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2).

```yaml
{{- $name := .Values.namePrefix -}}
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ $name }}-mongodb-mcp
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: mongodb-mcp
spec:
  replicas: {{ .Values.mongodbMcp.replicas }}
  selector:
    matchLabels:
      app.kubernetes.io/name: data-agent
      app.kubernetes.io/component: mongodb-mcp
  template:
    metadata:
      labels:
        app.kubernetes.io/name: data-agent
        app.kubernetes.io/component: mongodb-mcp
    spec:
      enableServiceLinks: false
      imagePullSecrets:
        {{- range .Values.imagePullSecrets }}
        - name: {{ . }}
        {{- end }}
      containers:
        - name: mongodb-mcp
          image: "{{ .Values.mongodbMcp.image }}:{{ required "mongodbMcp.tag is required" .Values.mongodbMcp.tag }}"
          imagePullPolicy: {{ .Values.imagePullPolicy }}
          ports:
            - name: http
              containerPort: {{ .Values.mongodbMcp.port }}
          env:
            - name: SERVER_PORT
              value: {{ .Values.mongodbMcp.port | quote }}
            {{- range $k, $v := .Values.mongodbMcp.env }}
            {{- if not (empty $v) }}
            - name: {{ $k }}
              value: {{ $v | toString | quote }}
            {{- end }}
            {{- end }}
          resources:
            {{- toYaml .Values.mongodbMcp.resources | nindent 12 }}
          # The server's own GET /health also asks MongoDB. A pod must not
          # be taken out of service because the database is slow, so the
          # checks only ask whether the port is open.
          startupProbe:
            tcpSocket:
              port: http
            periodSeconds: 5
            failureThreshold: 30
          readinessProbe:
            tcpSocket:
              port: http
            periodSeconds: 10
          livenessProbe:
            tcpSocket:
              port: http
            periodSeconds: 30
---
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-mongodb-mcp
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: mongodb-mcp
spec:
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: mongodb-mcp
  ports:
    - name: http
      port: {{ .Values.mongodbMcp.port }}
      targetPort: http
```

### `deploy/argocd/charts/data-agent/templates/milvus-mcp.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2).

```yaml
{{- $name := .Values.namePrefix -}}
{{- $ns := .Release.Namespace -}}
{{- $secret := .Values.secret -}}
{{- if and .Values.milvus.enabled (or .Values.milvusMcp.env.MILVUS_HOST .Values.milvusMcp.env.MILVUS_PORT) }}
{{- fail "milvus.enabled is true, so the chart sets MILVUS_HOST and MILVUS_PORT itself. Remove both lines from milvusMcp.env." }}
{{- end }}
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ $name }}-milvus-mcp
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-mcp
spec:
  replicas: {{ .Values.milvusMcp.replicas }}
  selector:
    matchLabels:
      app.kubernetes.io/name: data-agent
      app.kubernetes.io/component: milvus-mcp
  template:
    metadata:
      labels:
        app.kubernetes.io/name: data-agent
        app.kubernetes.io/component: milvus-mcp
    spec:
      enableServiceLinks: false
      imagePullSecrets:
        {{- range .Values.imagePullSecrets }}
        - name: {{ . }}
        {{- end }}
      containers:
        - name: milvus-mcp
          image: "{{ .Values.milvusMcp.image }}:{{ required "milvusMcp.tag is required" .Values.milvusMcp.tag }}"
          imagePullPolicy: {{ .Values.imagePullPolicy }}
          ports:
            - name: http
              containerPort: {{ .Values.milvusMcp.port }}
          env:
            - name: SERVER_PORT
              value: {{ .Values.milvusMcp.port | quote }}
            {{- if .Values.milvus.enabled }}
            # The Milvus of this same release.
            - name: MILVUS_HOST
              value: {{ $name }}-milvus.{{ $ns }}.svc.cluster.local
            - name: MILVUS_PORT
              value: {{ .Values.milvus.port | quote }}
            {{- end }}
            {{- range $k, $v := .Values.milvusMcp.env }}
            {{- if not (empty $v) }}
            - name: {{ $k }}
              value: {{ $v | toString | quote }}
            {{- end }}
            {{- end }}
            - name: OBJECT_STORAGE_ACCESS_KEY
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.s3AccessKey }}
            - name: OBJECT_STORAGE_SECRET_KEY
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.s3SecretKey }}
          resources:
            {{- toYaml .Values.milvusMcp.resources | nindent 12 }}
          # The server's own GET /health also asks Milvus. A pod must not be
          # taken out of service because Milvus is slow, so the checks only
          # ask whether the port is open.
          startupProbe:
            tcpSocket:
              port: http
            periodSeconds: 5
            failureThreshold: 30
          readinessProbe:
            tcpSocket:
              port: http
            periodSeconds: 10
          livenessProbe:
            tcpSocket:
              port: http
            periodSeconds: 30
---
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-milvus-mcp
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-mcp
spec:
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-mcp
  ports:
    - name: http
      port: {{ .Values.milvusMcp.port }}
      targetPort: http
```

### `deploy/argocd/charts/data-agent/templates/postgres.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2). The database and its disk.

```yaml
{{- $name := .Values.namePrefix -}}
{{- $secret := .Values.secret -}}
{{- $pg := .Values.postgres -}}
# The data agent's own Postgres: chats, accounts, admins, approvals.
# One database per environment. Stage and production never share one.
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: {{ $name }}-postgres-data
  annotations:
    # The disk holds the data, so it must outlive everything else: Argo CD
    # never removes it, also not when the Application is deleted.
    helm.sh/resource-policy: keep
    argocd.argoproj.io/sync-options: Prune=false,Delete=false
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: postgres
spec:
  accessModes:
    {{- toYaml $pg.persistence.accessModes | nindent 4 }}
  storageClassName: {{ $pg.persistence.storageClass | quote }}
  resources:
    requests:
      storage: {{ $pg.persistence.size | quote }}
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ $name }}-postgres
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: postgres
spec:
  # Exactly one. Two Postgres processes must never open the same data folder.
  replicas: 1
  strategy:
    type: Recreate
  selector:
    matchLabels:
      app.kubernetes.io/name: data-agent
      app.kubernetes.io/component: postgres
  template:
    metadata:
      labels:
        app.kubernetes.io/name: data-agent
        app.kubernetes.io/component: postgres
        {{- if not .Values.dataPodsIstioSidecar }}
        sidecar.istio.io/inject: "false"
        {{- end }}
      {{- if not .Values.dataPodsIstioSidecar }}
      # No Istio sidecar, so that the door for pgAdmin (external-access.yaml)
      # reaches Postgres directly.
      annotations:
        sidecar.istio.io/inject: "false"
      {{- end }}
    spec:
      enableServiceLinks: false
      imagePullSecrets:
        {{- range .Values.imagePullSecrets }}
        - name: {{ . }}
        {{- end }}
      containers:
        - name: postgres
          image: "{{ $pg.image }}:{{ $pg.tag }}"
          imagePullPolicy: {{ .Values.imagePullPolicy }}
          ports:
            - name: postgres
              containerPort: {{ $pg.port }}
          env:
            # User, database and password are created when Postgres starts
            # on an empty disk. On a disk that already holds a database
            # these three lines change nothing.
            - name: POSTGRES_USER
              value: {{ $pg.user | quote }}
            - name: POSTGRES_DB
              value: {{ $pg.database | quote }}
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: {{ $secret.name }}
                  key: {{ $secret.keys.postgresPassword }}
            - name: PGPORT
              value: {{ $pg.port | quote }}
            # A sub-folder of the disk, as the Postgres image asks for.
            - name: PGDATA
              value: /var/lib/postgresql/data/pgdata
          volumeMounts:
            - name: data
              mountPath: /var/lib/postgresql/data
          resources:
            {{- toYaml $pg.resources | nindent 12 }}
          # Asks over the network address, not the local socket, so that
          # "ready" is only reported once other pods can really connect.
          startupProbe:
            exec:
              command: ["pg_isready", "-h", "127.0.0.1", "-U", {{ $pg.user | quote }}, "-d", {{ $pg.database | quote }}]
            periodSeconds: 5
            timeoutSeconds: 5
            failureThreshold: 60
          readinessProbe:
            exec:
              command: ["pg_isready", "-h", "127.0.0.1", "-U", {{ $pg.user | quote }}, "-d", {{ $pg.database | quote }}]
            periodSeconds: 10
            timeoutSeconds: 5
          livenessProbe:
            exec:
              command: ["pg_isready", "-h", "127.0.0.1", "-U", {{ $pg.user | quote }}, "-d", {{ $pg.database | quote }}]
            periodSeconds: 30
            timeoutSeconds: 5
      volumes:
        - name: data
          persistentVolumeClaim:
            claimName: {{ $name }}-postgres-data
---
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-postgres
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: postgres
spec:
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: postgres
  ports:
    - name: tcp-postgres
      port: {{ $pg.port }}
      targetPort: postgres
```

### `deploy/argocd/charts/data-agent/templates/milvus.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2). Added 2026-11-29: Milvus, etcd, MinIO and Attu.

```yaml
{{- if .Values.milvus.enabled }}
{{- $name := .Values.namePrefix -}}
{{- $m := .Values.milvus -}}
# The data agent's own Milvus. One per environment.
#
# Four programs, the same four that "docker ps" shows on 10.240.35.180:
#   etcd    the list of collections, fields and indexes
#   MinIO   the vectors and the index files
#   Milvus  the database itself (asks etcd and MinIO)
#   Attu    the web page for looking into Milvus
#
# Each of the first three keeps its data on a disk of its own.
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: {{ $name }}-milvus-etcd-data
  annotations:
    # The three Milvus disks hold the data, so Argo CD never removes them,
    # also not when the Application is deleted.
    helm.sh/resource-policy: keep
    argocd.argoproj.io/sync-options: Prune=false,Delete=false
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-etcd
spec:
  accessModes:
    {{- toYaml $m.etcd.persistence.accessModes | nindent 4 }}
  storageClassName: {{ $m.etcd.persistence.storageClass | quote }}
  resources:
    requests:
      storage: {{ $m.etcd.persistence.size | quote }}
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: {{ $name }}-milvus-minio-data
  annotations:
    helm.sh/resource-policy: keep
    argocd.argoproj.io/sync-options: Prune=false,Delete=false
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-minio
spec:
  accessModes:
    {{- toYaml $m.minio.persistence.accessModes | nindent 4 }}
  storageClassName: {{ $m.minio.persistence.storageClass | quote }}
  resources:
    requests:
      storage: {{ $m.minio.persistence.size | quote }}
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: {{ $name }}-milvus-data
  annotations:
    helm.sh/resource-policy: keep
    argocd.argoproj.io/sync-options: Prune=false,Delete=false
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus
spec:
  accessModes:
    {{- toYaml $m.persistence.accessModes | nindent 4 }}
  storageClassName: {{ $m.persistence.storageClass | quote }}
  resources:
    requests:
      storage: {{ $m.persistence.size | quote }}
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ $name }}-milvus-etcd
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-etcd
spec:
  # Exactly one. Two etcd processes must never open the same data folder.
  replicas: 1
  strategy:
    type: Recreate
  selector:
    matchLabels:
      app.kubernetes.io/name: data-agent
      app.kubernetes.io/component: milvus-etcd
  template:
    metadata:
      labels:
        app.kubernetes.io/name: data-agent
        app.kubernetes.io/component: milvus-etcd
        {{- if not .Values.dataPodsIstioSidecar }}
        sidecar.istio.io/inject: "false"
        {{- end }}
      {{- if not .Values.dataPodsIstioSidecar }}
      annotations:
        sidecar.istio.io/inject: "false"
      {{- end }}
    spec:
      # No automatic <SERVICE>_PORT variables. etcd reads every variable
      # that starts with ETCD_ as a setting, so none may arrive by accident.
      enableServiceLinks: false
      imagePullSecrets:
        {{- range .Values.imagePullSecrets }}
        - name: {{ . }}
        {{- end }}
      containers:
        - name: etcd
          image: "{{ $m.etcd.image }}:{{ $m.etcd.tag }}"
          imagePullPolicy: {{ .Values.imagePullPolicy }}
          # The same settings as in Milvus's own docker-compose file. The
          # data goes into a sub-folder of the disk, which etcd creates
          # with the access rights it wants.
          command:
            - etcd
            - --advertise-client-urls=http://{{ $name }}-milvus-etcd:{{ $m.etcd.port }}
            - --listen-client-urls=http://0.0.0.0:{{ $m.etcd.port }}
            - --data-dir=/etcd/data
          env:
            - name: ETCD_AUTO_COMPACTION_MODE
              value: revision
            - name: ETCD_AUTO_COMPACTION_RETENTION
              value: "1000"
            - name: ETCD_QUOTA_BACKEND_BYTES
              value: "4294967296"
            - name: ETCD_SNAPSHOT_COUNT
              value: "50000"
          ports:
            - name: client
              containerPort: {{ $m.etcd.port }}
          volumeMounts:
            - name: data
              mountPath: /etcd
          resources:
            {{- toYaml $m.etcd.resources | nindent 12 }}
          startupProbe:
            tcpSocket:
              port: client
            periodSeconds: 5
            failureThreshold: 60
          readinessProbe:
            exec:
              command: ["etcdctl", "--endpoints=http://127.0.0.1:{{ $m.etcd.port }}", "endpoint", "health"]
            periodSeconds: 10
            timeoutSeconds: 10
          livenessProbe:
            tcpSocket:
              port: client
            periodSeconds: 30
      volumes:
        - name: data
          persistentVolumeClaim:
            claimName: {{ $name }}-milvus-etcd-data
---
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-milvus-etcd
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-etcd
spec:
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-etcd
  ports:
    - name: tcp-etcd
      port: {{ $m.etcd.port }}
      targetPort: client
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ $name }}-milvus-minio
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-minio
spec:
  replicas: 1
  strategy:
    type: Recreate
  selector:
    matchLabels:
      app.kubernetes.io/name: data-agent
      app.kubernetes.io/component: milvus-minio
  template:
    metadata:
      labels:
        app.kubernetes.io/name: data-agent
        app.kubernetes.io/component: milvus-minio
        {{- if not .Values.dataPodsIstioSidecar }}
        sidecar.istio.io/inject: "false"
        {{- end }}
      {{- if not .Values.dataPodsIstioSidecar }}
      annotations:
        sidecar.istio.io/inject: "false"
      {{- end }}
    spec:
      # No automatic <SERVICE>_PORT variables. MinIO reads variables that
      # start with MINIO_ as settings.
      enableServiceLinks: false
      imagePullSecrets:
        {{- range .Values.imagePullSecrets }}
        - name: {{ . }}
        {{- end }}
      containers:
        - name: minio
          image: "{{ $m.minio.image }}:{{ $m.minio.tag }}"
          imagePullPolicy: {{ .Values.imagePullPolicy }}
          # No user and password are set: MinIO then uses the pair that is
          # built into the image, and Milvus uses the same pair by default.
          args:
            - minio
            - server
            - /minio_data
            - --address
            - ":{{ $m.minio.port }}"
            - --console-address
            - ":9001"
          ports:
            - name: api
              containerPort: {{ $m.minio.port }}
          volumeMounts:
            - name: data
              mountPath: /minio_data
          resources:
            {{- toYaml $m.minio.resources | nindent 12 }}
          startupProbe:
            httpGet:
              path: /minio/health/live
              port: api
            periodSeconds: 5
            failureThreshold: 60
          readinessProbe:
            httpGet:
              path: /minio/health/live
              port: api
            periodSeconds: 10
            timeoutSeconds: 5
          livenessProbe:
            httpGet:
              path: /minio/health/live
              port: api
            periodSeconds: 30
            timeoutSeconds: 5
      volumes:
        - name: data
          persistentVolumeClaim:
            claimName: {{ $name }}-milvus-minio-data
---
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-milvus-minio
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-minio
spec:
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus-minio
  ports:
    - name: tcp-minio
      port: {{ $m.minio.port }}
      targetPort: api
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ $name }}-milvus
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus
spec:
  # Exactly one: this is Milvus "standalone", one process on its own data.
  replicas: 1
  strategy:
    type: Recreate
  selector:
    matchLabels:
      app.kubernetes.io/name: data-agent
      app.kubernetes.io/component: milvus
  template:
    metadata:
      labels:
        app.kubernetes.io/name: data-agent
        app.kubernetes.io/component: milvus
        {{- if not .Values.dataPodsIstioSidecar }}
        sidecar.istio.io/inject: "false"
        {{- end }}
      {{- if not .Values.dataPodsIstioSidecar }}
      annotations:
        sidecar.istio.io/inject: "false"
      {{- end }}
    spec:
      # No automatic <SERVICE>_PORT variables. Milvus reads variables as
      # settings too.
      enableServiceLinks: false
      # Time to finish writing before the pod is stopped.
      terminationGracePeriodSeconds: 60
      imagePullSecrets:
        {{- range .Values.imagePullSecrets }}
        - name: {{ . }}
        {{- end }}
      containers:
        - name: milvus
          image: "{{ $m.image }}:{{ $m.tag }}"
          imagePullPolicy: {{ .Values.imagePullPolicy }}
          args: ["milvus", "run", "standalone"]
          env:
            # The etcd and the MinIO of this same release.
            - name: ETCD_ENDPOINTS
              value: {{ $name }}-milvus-etcd:{{ $m.etcd.port }}
            - name: MINIO_ADDRESS
              value: {{ $name }}-milvus-minio:{{ $m.minio.port }}
          ports:
            - name: milvus
              containerPort: {{ $m.port }}
            - name: health
              containerPort: {{ $m.healthPort }}
          volumeMounts:
            - name: data
              mountPath: /var/lib/milvus
          resources:
            {{- toYaml $m.resources | nindent 12 }}
          # /healthz is Milvus's own answer to "are you working". If etcd or
          # MinIO is not up yet, Milvus stops and is started again until
          # they are. A few restarts right after a first sync are normal.
          startupProbe:
            httpGet:
              path: /healthz
              port: health
            periodSeconds: 10
            timeoutSeconds: 5
            failureThreshold: 60
          readinessProbe:
            httpGet:
              path: /healthz
              port: health
            periodSeconds: 10
            timeoutSeconds: 5
          livenessProbe:
            httpGet:
              path: /healthz
              port: health
            periodSeconds: 30
            timeoutSeconds: 10
            failureThreshold: 5
      volumes:
        - name: data
          persistentVolumeClaim:
            claimName: {{ $name }}-milvus-data
---
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-milvus
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus
spec:
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus
  ports:
    - name: tcp-milvus
      port: {{ $m.port }}
      targetPort: milvus
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ $name }}-attu
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: attu
spec:
  replicas: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: data-agent
      app.kubernetes.io/component: attu
  template:
    metadata:
      labels:
        app.kubernetes.io/name: data-agent
        app.kubernetes.io/component: attu
        {{- if not .Values.dataPodsIstioSidecar }}
        sidecar.istio.io/inject: "false"
        {{- end }}
      {{- if not .Values.dataPodsIstioSidecar }}
      annotations:
        sidecar.istio.io/inject: "false"
      {{- end }}
    spec:
      enableServiceLinks: false
      imagePullSecrets:
        {{- range .Values.imagePullSecrets }}
        - name: {{ . }}
        {{- end }}
      containers:
        - name: attu
          image: "{{ $m.attu.image }}:{{ $m.attu.tag }}"
          imagePullPolicy: {{ .Values.imagePullPolicy }}
          env:
            # The address Attu offers in its "connect" form: the Milvus of
            # this same release.
            - name: MILVUS_URL
              value: {{ $name }}-milvus:{{ $m.port }}
            - name: SERVER_PORT
              value: {{ $m.attu.port | quote }}
          ports:
            - name: http
              containerPort: {{ $m.attu.port }}
          resources:
            {{- toYaml $m.attu.resources | nindent 12 }}
          startupProbe:
            tcpSocket:
              port: http
            periodSeconds: 5
            failureThreshold: 60
          readinessProbe:
            tcpSocket:
              port: http
            periodSeconds: 10
          livenessProbe:
            tcpSocket:
              port: http
            periodSeconds: 30
{{- end }}
```

### `deploy/argocd/charts/data-agent/templates/external-access.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2). Added 2026-11-29: the doors from outside the cluster.

```yaml
{{- $name := .Values.namePrefix -}}
{{- $ext := .Values.externalAccess -}}
# Doors from outside the cluster (for example your PC).
#
# A Service of type NodePort opens one port number on every machine of the
# cluster and passes what arrives there on to one program. The address from
# outside is therefore:   <IP of any cluster machine>:<port number>
#
# A door exists only if its number is set in the values file. Everything
# inside the cluster keeps using the internal names and is not affected.
{{- if $ext.postgresNodePort }}
---
# For pgAdmin. Postgres asks for the password from the Secret.
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-postgres-external
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: postgres
spec:
  type: NodePort
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: postgres
  ports:
    - name: tcp-postgres
      port: {{ .Values.postgres.port }}
      targetPort: postgres
      nodePort: {{ $ext.postgresNodePort | int }}
{{- end }}
{{- if and .Values.milvus.enabled $ext.attuNodePort }}
---
# The Attu page, for a browser. Attu has no login of its own.
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-attu-external
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: attu
spec:
  type: NodePort
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: attu
  ports:
    - name: http-attu
      port: {{ .Values.milvus.attu.port }}
      targetPort: http
      nodePort: {{ $ext.attuNodePort | int }}
{{- end }}
{{- if and .Values.milvus.enabled $ext.milvusNodePort }}
---
# Milvus itself, for copying data in and for programs outside the cluster
# that write vectors. Milvus asks for no password, as on the server.
apiVersion: v1
kind: Service
metadata:
  name: {{ $name }}-milvus-external
  labels:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus
spec:
  type: NodePort
  selector:
    app.kubernetes.io/name: data-agent
    app.kubernetes.io/component: milvus
  ports:
    - name: tcp-milvus
      port: {{ .Values.milvus.port }}
      targetPort: milvus
      nodePort: {{ $ext.milvusNodePort | int }}
{{- end }}
```

### `deploy/argocd/charts/data-agent/templates/virtualservice.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2).

```yaml
{{- if .Values.virtualService.enabled }}
{{- $vs := .Values.virtualService }}
# Forwarding rule:
#   {{ $vs.path }} and {{ $vs.path }}/...  ->  frontend, path unchanged
#
# The backend and the two MCP servers are not forwarded. The browser only
# talks to the frontend server, which passes backend calls on by itself.
# The login paths (/auth/...) are forwarded on the same host by the
# defect-studio rule, so they are not repeated here.
---
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: {{ $vs.name }}
spec:
  hosts:
    {{- toYaml $vs.hosts | nindent 4 }}
  gateways:
    {{- toYaml $vs.gateways | nindent 4 }}
  http:
    {{- if $vs.redirectHttpToHttps }}
    # http -> https
    - match:
        - port: 80
          uri:
            prefix: {{ $vs.path }}
      redirect:
        scheme: https
        port: 443
        redirectCode: 308
    {{- end }}
    # Both spellings are forwarded and neither is redirected here: the
    # frontend itself redirects {{ $vs.path }}/ to {{ $vs.path }}, so a redirect in the
    # other direction at this point would loop forever.
    # No timeout is set: Istio leaves it off by default, so long answers
    # are not cut.
    - match:
        - uri:
            exact: {{ $vs.path }}
        - uri:
            prefix: {{ $vs.path }}/
      {{- if $vs.removeCookies }}
      headers:
        request:
          remove:
            - cookie
      {{- end }}
      route:
        - destination:
            host: {{ .Values.namePrefix }}-frontend.{{ .Release.Namespace }}.svc.cluster.local
            port:
              number: {{ .Values.frontend.port }}
{{- end }}
```

### `deploy/argocd/environments/stage/data-agent.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2). Fill in the four tags (B1).

```yaml
# Stage values for the data-agent chart.
# Referenced by the data-agent-stage Argo CD Application.
# Address: https://stage.gtrai.sec.samsung.net/data-agent   Namespace: dice-stage
#
# No passwords or keys in this file. They are in the Kubernetes Secret named
# below, which is created by hand in dice-stage.
#
# The database is not set here. Stage gets its own Postgres from the chart
# (pod data-agent-postgres in dice-stage), and the chart points the backend
# at it.
#
# Milvus is not set here either. Stage gets its own Milvus, with etcd, MinIO
# and Attu, from the chart (pod data-agent-milvus in dice-stage), and the
# chart points the Milvus MCP server at it. It starts empty.

namePrefix: data-agent

# Doors from your PC into stage: <IP of any cluster machine>:<number>.
# A number can be used only once in the whole cluster. 0 closes a door.
externalAccess:
  # pgAdmin. Asks for the stage database password.
  postgresNodePort: 31432
  # Attu in a browser: http://<IP>:31110
  attuNodePort: 31110
  # Milvus itself, for copying the data in.
  milvusNodePort: 31530

secret:
  # Must exist in dice-stage before the first sync (NOT in git).
  name: data-agent-stage-secrets

backend:
  # The tag printed when the image was pushed, for example "2026.11.26-7561e6b".
  tag: ""
  env:
    OBJECT_STORAGE_BUCKET: "cosmo-storage"
    OBJECT_STORAGE_ENDPOINT: "https://s3.ap-northeast-2.samsungspc.com"
    ROOT_MODEL_OPENAPI_MODEL: "openai/qwen/qwen3.8-flash-next"
    ROOT_MODEL_OPENAPI_ENDPOINT: "https://mlp-service.n10.sr-cloud.com/service-gtr-ai-vision-dice-agent/v1"
    ROOT_MODEL_OPENAPI_MODEL_ID: "605"
    TITLE_MODEL_OPENAPI_MODEL: "openai/qwen/qwen3.8-flash-next"
    TITLE_MODEL_OPENAPI_ENDPOINT: "https://mlp-service.n10.sr-cloud.com/service-gtr-ai-vision-dice-agent/v1"
    TITLE_MODEL_OPENAPI_MODEL_ID: "81"

frontend:
  tag: ""

mongodbMcp:
  tag: ""
  env:
    MONGODB_HOST: "dev.gtrai.sec.samsung.net"
    MONGODB_PORT: "27017"
    MONGODB_DB_NAME: "cosmoData"

milvusMcp:
  tag: ""
  env:
    # No MILVUS_HOST and MILVUS_PORT: the chart sets them to the Milvus of
    # stage. The database below is created when the data is copied in.
    MILVUS_DB_NAME: "cosmoData"
    FEATURE_EXTRACTOR_HOST: "10.240.28.235"
    FEATURE_EXTRACTOR_PORT: "24502"
    OBJECT_STORAGE_BUCKET: "cosmo-storage"
    OBJECT_STORAGE_ENDPOINT: "https://s3.ap-northeast-2.samsungspc.com"

virtualService:
  enabled: true
  name: data-agent-stage
  hosts:
    - stage.gtrai.sec.samsung.net
  gateways:
    - istio-system/platform-gateway
  redirectHttpToHttps: true
```

### `deploy/argocd/environments/production/data-agent.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2). Tags in D2, the switch in D8.

```yaml
# Production values for the data-agent chart.
# Referenced by the data-agent-prod Argo CD Application.
# Address: https://dice.gtrai.sec.samsung.net/data-agent   Namespace: dice
#
# No passwords or keys in this file. They are in the Kubernetes Secret named
# below, which is created by hand in dice.
#
# The database is not set here. Production gets its own Postgres from the
# chart (pod data-agent-postgres in dice), and the chart points the backend
# at it. It starts empty. The Postgres on 10.240.35.180 is not used.
#
# Milvus is not set here either. Production gets its own Milvus, with etcd,
# MinIO and Attu, from the chart (pod data-agent-milvus in dice), and the
# chart points the Milvus MCP server at it. It starts empty. The Milvus on
# 10.240.35.180 is only the place the data is copied from.

namePrefix: data-agent

# Doors from your PC into production: <IP of any cluster machine>:<number>.
# A number can be used only once in the whole cluster. 0 closes a door.
externalAccess:
  # pgAdmin. Asks for the production database password.
  postgresNodePort: 30432
  # Attu in a browser: http://<IP>:30110
  attuNodePort: 30110
  # Milvus itself, for copying the data in and for programs that write
  # vectors from outside the cluster.
  milvusNodePort: 30530

secret:
  # Must exist in dice before the first sync (NOT in git).
  name: data-agent-prod-secrets

backend:
  # Copy the four tags from the stage file (../stage/data-agent.yaml), and
  # only after that version passed the stage test.
  tag: ""
  env:
    OBJECT_STORAGE_BUCKET: "cosmo-storage"
    OBJECT_STORAGE_ENDPOINT: "https://s3.ap-northeast-2.samsungspc.com"
    ROOT_MODEL_OPENAPI_MODEL: "openai/qwen/qwen3.8-flash-next"
    ROOT_MODEL_OPENAPI_ENDPOINT: "https://mlp-service.n10.sr-cloud.com/service-gtr-ai-vision-dice-agent/v1"
    ROOT_MODEL_OPENAPI_MODEL_ID: "605"
    TITLE_MODEL_OPENAPI_MODEL: "openai/qwen/qwen3.8-flash-next"
    TITLE_MODEL_OPENAPI_ENDPOINT: "https://mlp-service.n10.sr-cloud.com/service-gtr-ai-vision-dice-agent/v1"
    TITLE_MODEL_OPENAPI_MODEL_ID: "81"

frontend:
  tag: ""

mongodbMcp:
  tag: ""
  env:
    MONGODB_HOST: "dev.gtrai.sec.samsung.net"
    MONGODB_PORT: "27017"
    MONGODB_DB_NAME: "cosmoData"

milvusMcp:
  tag: ""
  env:
    # No MILVUS_HOST and MILVUS_PORT: the chart sets them to the Milvus of
    # production. The database below is created when the data is copied in.
    MILVUS_DB_NAME: "cosmoData"
    FEATURE_EXTRACTOR_HOST: "10.240.28.235"
    FEATURE_EXTRACTOR_PORT: "24502"
    OBJECT_STORAGE_BUCKET: "cosmo-storage"
    OBJECT_STORAGE_ENDPOINT: "https://s3.ap-northeast-2.samsungspc.com"

virtualService:
  # false: the containers run, but nobody is sent to them. People keep
  # reaching the server 10.240.35.180 through the rule that was made by hand.
  # true: the switch. This rule replaces the hand-made one, which has the
  # same name on purpose, so the change happens in one step.
  enabled: false
  name: data-agent
  hosts:
    - dice.gtrai.sec.samsung.net
  gateways:
    - istio-system/platform-gateway
  redirectHttpToHttps: true
```

### `deploy/argocd/applications/data-agent-stage.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2). Fill in the repo address (B1). Pasted into Argo CD in C2.

```yaml
# Argo CD Application for the data agent on stage.
# Pasted into Argo CD by hand (guide, step C2). Argo CD does not read this
# file from the repo; it is kept here so that the text is not lost.
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: data-agent-stage
  namespace: argocd
  finalizers:
    # Deleting this Application also deletes everything it created.
    - resources-finalizer.argocd.argoproj.io
spec:
  project: dice
  source:
    # The backend repo on the company GitHub.
    repoURL: https://github.sec.samsung.net/GT8-AutomationVision/cosmo-data-agent-backend.git
    # The one branch Argo CD reads. Deployment files count only on this branch.
    targetRevision: master
    path: deploy/argocd/charts/data-agent
    helm:
      releaseName: data-agent
      valueFiles:
        - ../../environments/stage/data-agent.yaml
  destination:
    server: https://kubernetes.default.svc
    namespace: dice-stage
  syncPolicy:
    # No "automated" block: syncing is by hand.
    syncOptions:
      - CreateNamespace=false
```

### `deploy/argocd/applications/data-agent-prod.yaml`

Part of the folder `deploy/argocd/` of the backend repo (B2). Fill in the repo address (B1). Pasted into Argo CD in D3.

```yaml
# Argo CD Application for the data agent in production.
# Pasted into Argo CD by hand (guide, step D3). Argo CD does not read this
# file from the repo; it is kept here so that the text is not lost.
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: data-agent-prod
  namespace: argocd
  finalizers:
    # Deleting this Application also deletes everything it created.
    - resources-finalizer.argocd.argoproj.io
spec:
  project: dice
  source:
    # The backend repo on the company GitHub.
    repoURL: https://github.sec.samsung.net/GT8-AutomationVision/cosmo-data-agent-backend.git
    # The one branch Argo CD reads. Deployment files count only on this branch.
    targetRevision: master
    path: deploy/argocd/charts/data-agent
    helm:
      releaseName: data-agent
      valueFiles:
        - ../../environments/production/data-agent.yaml
  destination:
    server: https://kubernetes.default.svc
    namespace: dice
  syncPolicy:
    # No "automated" block: syncing is by hand.
    syncOptions:
      - CreateNamespace=false
```
