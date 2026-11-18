
# SatelliteML — GitHub Development Guide

**Contributor:** Dominic Mohrhardt  
**Environment:** SatelliteML JupyterLab  
**Linux account:** `dominic`

This guide explains how to connect your JupyterLab development environment to GitHub, download the
project, work on your own branch, and submit changes for review.

You only need to configure GitHub authentication once. Afterward, your everyday workflow is much
simpler.

## 1. Before Getting Started

You will need:

- A GitHub account: <https://github.com/>
- An accepted invitation to collaborate on the SatelliteML repository
- Access to your dedicated JupyterLab environment
- Your existing WireGuard and SSH tunnel credentials

If you haven't received a GitHub repository invitation, ask Adrien to send one.

The repository is located at:

<https://github.com/adrienabbey/SatelliteML>

### Access JupyterLab

Connect to WireGuard and establish your usual SSH tunnel to the Framework Desktop.

Then open:

<http://127.0.0.1:8889/lab>

Authenticate using your JupyterLab token.

For connection instructions, see [Clustering Onboarding](clustering-onboarding.md).

### Open a Linux terminal

In JupyterLab:

1. Select **File → New Launcher**, or click the `+` button.
2. Under **Other**, select **Terminal**.
3. A Linux shell should open.

Make sure you choose **Terminal**, not **Python Console**.

All commands in the following sections should be run in this Linux terminal, not Windows PowerShell.

## 2. Verify Your Environment

Run:

```bash
whoami
echo "$HOME"
pwd
git --version
```

Your username should be:

```text
dominic
```

Your home directory should be:

```text
/home/dominic
```

Git should report an installed version.

Check that your home directory is writable:

```bash
touch "$HOME/.write-test"
rm "$HOME/.write-test"
```

If any of these checks fail, contact Adrien before continuing.

### Understanding your directories

| Location | Purpose |
| --- | --- |
| `/home/dominic` | Persistent personal configuration and SSH keys |
| `/lab/workspaces` | Persistent source code and notebooks |
| `/lab/datasets` | Shared research datasets (read-only) |
| `/lab/results` | Generated experiment results |
| `/lab/models` | Saved model artifacts |

These directories are mounted from the host and persist across container restarts.

**Important:** Your Linux home directory and working directory are intentionally separate.

## 3. Configure GitHub SSH Authentication

GitHub supports SSH authentication for Git operations.

We will generate a dedicated SSH key within your JupyterLab environment.

This is separate from the SSH key you use to connect to the Framework Desktop or WSU-Sat.

### Step 3.1 — Check for existing keys

Run:

```bash
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"

ls -la "$HOME/.ssh"
```

If `id_ed25519` and `id_ed25519.pub` already exist, inspect them before proceeding. Do not overwrite
an existing private key.

Otherwise, continue.

### Step 3.2 — Generate a new SSH key

Run:

```bash
ssh-keygen -t ed25519 -a 64 \
  -f "$HOME/.ssh/id_ed25519" \
  -C "dominic-satelliteml-jupyter"
```

When asked for a passphrase, choose a strong passphrase and store it securely.

A passphrase protects your private key if someone obtains a copy of the file. You may need to enter
it when connecting to GitHub.

The command creates two files:

| File | Purpose |
| --- | --- |
| `~/.ssh/id_ed25519` | Private key — never share |
| `~/.ssh/id_ed25519.pub` | Public key — safe to add to GitHub |

Set their permissions:

```bash
chmod 600 "$HOME/.ssh/id_ed25519"
chmod 644 "$HOME/.ssh/id_ed25519.pub"
```

### Step 3.3 — Register the public key with GitHub

Display your public key:

```bash
cat "$HOME/.ssh/id_ed25519.pub"
```

Copy the entire output.

On GitHub:

1. Open **Settings** for your GitHub account.
2. Select **SSH and GPG keys**.
3. Click **New SSH key**.
4. Set the title to `SatelliteML JupyterLab`.
5. Select **Authentication Key**.
6. Paste your public key.
7. Save.

GitHub documentation:

<https://docs.github.com/en/authentication/connecting-to-github-with-ssh/adding-a-new-ssh-key-to-your-github-account>

Do not upload or share `id_ed25519` without the `.pub` suffix.

### Step 3.4 — Test GitHub authentication

Back in your JupyterLab terminal:

```bash
ssh -T git@github.com
```

On your first connection, SSH may ask you to verify GitHub's host key.

Compare the displayed fingerprint against GitHub's official published fingerprints before accepting:

<https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints>

If authentication succeeds, you should see something similar to:

```text
Hi YOUR_USERNAME! You've successfully authenticated,
but GitHub does not provide shell access.
```

GitHub may return exit code 1 even though authentication succeeded. The successful authentication
message is what matters.

If you receive `Permission denied (publickey)`, see the troubleshooting section below.

## 4. Configure Git Commit Attribution

Git records who authored each commit.

Configure your identity:

```bash
git config --global user.name "Dominic Mohrhardt"
git config --global user.email "YOUR_GITHUB_EMAIL"
```

Replace the email placeholder with an email recognized by your GitHub account.

If you'd rather keep your personal email address out of public commit records, use your
GitHub-provided `noreply` email address.

You can find that under GitHub **Settings → Emails**.

Verify:

```bash
git config --global user.name
git config --global user.email
```

This configuration is saved in `/home/dominic/.gitconfig` and persists when the container restarts.

## 5. Clone the SatelliteML Repository

Now download the repository into your workspace.

First, check that GitHub recognizes your repository access:

```bash
git ls-remote git@github.com:adrienabbey/SatelliteML.git HEAD
```

You should see a commit hash followed by `HEAD`.

Next, clone the repository:

```bash
cd /lab/workspaces

git clone git@github.com:adrienabbey/SatelliteML.git
```

Enter the cloned directory:

```bash
cd SatelliteML
```

Verify:

```bash
git status
git remote -v
```

The remote should reference:

```text
git@github.com:adrienabbey/SatelliteML.git
```

You now have a local working copy of the project.

In JupyterLab's file browser, navigate to the `SatelliteML` directory to open or create notebooks
and scripts.

**Important:** Git does not automatically upload your changes. You explicitly commit and push them
when you want to share them.

## 6. Create Your Working Branch

We use separate Git branches to keep experimental work isolated until it has been reviewed.

The default `main` branch contains the shared project code.

Before beginning a new piece of work, update your local `main` branch:

```bash
git switch main
git pull --ff-only
```

Create a new feature branch for the clustering work:

```bash
git switch -c dominic/environmental-clustering
```

Check your current branch:

```bash
git branch --show-current
```

Expected:

```text
dominic/environmental-clustering
```

You can now develop without directly modifying the shared `main` branch.

You do not need to create another branch for every small edit. Continue using this branch until the
related work is ready for review.

## 7. Work on Your ML Experiments

Create and edit notebooks or Python scripts within your cloned repository:

```text
/lab/workspaces/SatelliteML/
```

For example, you might create:

```text
SatelliteML/
    notebooks/
        environmental-clustering.ipynb
```

Use the existing shared environmental dataset directly:

```python
import pandas as pd

df = pd.read_parquet(
    "/lab/datasets/environmental/omni2_2025_v1/observations.parquet"
)

print("Observations:", len(df))

assert len(df) == 8760
```

Do not copy the dataset into the Git repository.

Keep generated artifacts outside the repository:

| Artifact | Location |
| --- | --- |
| Research notebooks and source code | `/lab/workspaces/SatelliteML` |
| Source datasets | `/lab/datasets` |
| Experimental results | `/lab/results` |
| Trained models | `/lab/models` |

Read [Clustering Onboarding](clustering-onboarding.md) for the detailed experiment requirements.

### Why this matters

The Git repository should contain the code needed to reproduce an experiment, not every generated
dataset or model.

For example, commit the Python implementation of K-Means clustering, but normally do not commit
large Parquet outputs or trained model binaries.

## 8. Save Your Changes to GitHub

After you've created or modified files, save them in JupyterLab.

Open a terminal and enter the repository:

```bash
cd /lab/workspaces/SatelliteML
```

### Step 8.1 — Inspect changes

```bash
git status
```

Git shows which files have been added or modified.

### Step 8.2 — Stage files

For example, if you created:

```text
notebooks/environmental-clustering.ipynb
```

Run:

```bash
git add notebooks/environmental-clustering.ipynb
```

Replace the example filename with your actual filename.

You can stage several files at once.

Before committing, inspect what you've staged:

```bash
git diff --cached --stat
git diff --cached --check
```

Avoid accidentally including access tokens, private keys, datasets, or large notebook outputs.

### Step 8.3 — Commit

Create a commit:

```bash
git commit -m "feat: add initial environmental clustering notebook"
```

A commit records a version of your changes in your local Git repository.

Commit messages should briefly describe what changed.

Useful prefixes include:

| Prefix | Purpose |
| --- | --- |
| `feat:` | Add functionality |
| `fix:` | Correct a problem |
| `docs:` | Update documentation |
| `refactor:` | Restructure code without changing its intended behavior |
| `test:` | Add or update tests |

### Step 8.4 — Push

Upload your branch to GitHub:

```bash
git push -u origin dominic/environmental-clustering
```

Your branch is now available on GitHub.

For later changes on this branch, you can usually use:

```bash
git push
```

## 9. Open a Pull Request

A pull request (PR) lets you propose merging your work into the shared project.

After pushing your branch:

1. Open <https://github.com/adrienabbey/SatelliteML>.
2. Select your `dominic/environmental-clustering` branch.
3. Click **Compare & pull request**, or use the **Pull requests** tab.
4. Set the destination branch to `main`.
5. Write a short description of your changes.
6. Submit the pull request for review.

A useful PR description includes:

- What the implementation does.
- What dataset it uses.
- How it was tested.
- Any known limitations.
- Relevant figures or results.

Adrien can review the implementation, ask questions, and suggest changes before merging.

If you make additional commits and push them to the same branch, the open PR updates automatically.

**Do not merge your own PR into `main` until the team has reviewed and approved it.**

## 10. Everyday Git Workflow

Once your initial setup is complete, the usual development process is:

```bash
cd /lab/workspaces/SatelliteML

# Confirm your current branch.
git branch --show-current

# Work on your files in JupyterLab.
# Save your files before continuing.

# Review changes.
git status

# Stage the files you want to commit.
git add path/to/changed-file.py

# Commit locally.
git commit -m "feat: describe the change"

# Push to GitHub.
git push
```

Replace `path/to/changed-file.py` with the file you actually edited.

### Starting another feature

After your previous work has been merged, update your local `main`:

```bash
git switch main
git pull --ff-only
```

Then create a new branch:

```bash
git switch -c dominic/next-feature
```

Make sure your previous work has been committed and your working tree is clean before switching
branches.

## 11. Troubleshooting

### `Could not create directory '/home/dominic/.ssh'`

Your home directory may not be writable or the updated container may not have been deployed.

Run:

```bash
whoami
echo "$HOME"
ls -ld "$HOME"
getent passwd "$(id -un)"
```

The username should be `dominic`, and the home directory should be `/home/dominic`.

Contact Adrien if the directory is missing, read-only, or owned by the wrong user.

### `Permission denied (publickey)`

First, verify your public key has been added to your GitHub account.

Then check your key files:

```bash
ls -la ~/.ssh
```

You should have:

```text
id_ed25519
id_ed25519.pub
```

Check permissions:

```bash
chmod 700 ~/.ssh
chmod 600 ~/.ssh/id_ed25519
chmod 644 ~/.ssh/id_ed25519.pub
```

Try again:

```bash
ssh -T git@github.com
```

If necessary, use:

```bash
ssh -vT git@github.com
```

This produces diagnostic output showing which SSH identities are being attempted. Do not share
private key contents.

### `Repository not found`

Confirm that:

- You accepted the GitHub repository invitation.
- Your SSH key is associated with the correct GitHub account.
- The repository URL is correct.

Successful GitHub SSH authentication does not automatically grant access to every private
repository.

### `fatal: not a git repository`

You are probably outside the repository directory.

Run:

```bash
cd /lab/workspaces/SatelliteML
```

Then retry.

### Git reports conflicting changes

Do not run `git reset --hard` or force-push unless you understand the consequences and have
coordinated with the team.

Check:

```bash
git status
git branch --show-current
```

Ask for help before discarding changes or rewriting shared Git history.

### My work disappeared after restarting JupyterLab

Files saved inside `/lab/workspaces` and `/home/dominic` should persist.

Check:

```bash
echo "$HOME"
ls -la /lab/workspaces
```

Code written outside persistent mounts may not survive container recreation.

Contact Adrien if the expected workspace files are missing.

## 12. Security Guidelines

- Keep your GitHub SSH private key private.
- Use a passphrase on your SSH key.
- Enable MFA on your GitHub account.
- Do not commit authentication tokens or credentials.
- Do not commit research datasets or large model artifacts.
- Use your own GitHub account for commits.
- Work on feature branches rather than directly on `main`.
- Request review before merging changes.

Your SSH key is stored on the Framework Desktop in your persistent container home. The host
administrator can access that storage, so treat it as a trusted development environment.

You can revoke your JupyterLab SSH key from GitHub **Settings → SSH and GPG keys** if the
environment is retired or the key is compromised.

## 13. Initial Setup Checklist

- [ ] GitHub account created and secured
- [ ] SatelliteML repository invitation accepted
- [ ] JupyterLab terminal opened
- [ ] Linux home directory verified
- [ ] GitHub SSH key generated
- [ ] Public key added to GitHub
- [ ] SSH authentication tested
- [ ] Git author identity configured
- [ ] SatelliteML repository cloned
- [ ] Feature branch created
- [ ] First notebook or source file created
- [ ] Changes committed and pushed
- [ ] Pull request opened

## Additional References

- [GitHub SSH
  authentication](https://docs.github.com/en/authentication/connecting-to-github-with-ssh)
- [GitHub SSH host
  fingerprints](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints)
- [GitHub pull requests](https://docs.github.com/en/pull-requests)
- [SatelliteML clustering onboarding](clustering-onboarding.md)
- [SatelliteML research plan](research-plan.md)
