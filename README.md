# jawm

*just another workflow manager*

[![Documentation](https://img.shields.io/badge/docs-jawm-blue?style=for-the-badge)](https://bioinformatics.age.mpg.de/jawm/)

`jawm` is a lightweight, Python-native workflow manager for building reproducible, dependency-aware workflows across different execution environments.

It is designed for researchers, data scientists, and engineers who want the flexibility of Python without committing to a heavyweight workflow framework, a custom DSL, or an external orchestration service.

## Why?

- Python based and python-like
- Continuous smooth learning curve
- Workflow code fully independent of framework
- Notebook ready and data scientist friendly
- Local and external storage agnostic
- Executors: local, Slurm, Kubernetes
- Containers: Docker, Apptainer
- Reusable local and remote workflow modules
- Traceable execution records

## Installation

Install the latest release from PyPI:

```bash
pip install jawm
```

Or install with optional dependencies (e.g. `pandas`, `openpyxl`):

```bash
pip install "jawm[full]"
```

To install the latest development version directly from GitHub:

```bash
pip install "git+https://github.com/mpg-age-bioinformatics/jawm.git"
```

The development version can also be installed with optional dependencies:

```bash
pip install "jawm[full] @ git+https://github.com/mpg-age-bioinformatics/jawm.git"
```

*Note*: Installing with jawm[full] may fail on some systems because it pulls in `pandas`, which can require native compilation if no prebuilt wheel is available. Additionally, you can add `--upgrade-strategy only-if-needed` to avoid unnecessary dependency upgrades, and `--user` if you don’t have permission to write to site-packages. If you run into installation issues, try upgrading packaging tools first: `python -m pip install -U pip setuptools wheel`.

## Quick example

```python
import jawm

p = jawm.Process(
    name="hello_world",
    script="""#!/bin/bash
echo "Hello from jawm"
""",
)

p.execute()
```

Save the example as `hello.py` and run it with:

```bash
jawm hello.py
```

jawm executes the process locally by default and records its generated script, output, exit code, and runtime metadata under `./logs`.

## Demo module

Clone the public demo module and run its simple workflow:

```bash
git clone https://github.com/mpg-age-bioinformatics/jawm_demo.git
cd jawm_demo
jawm simple.py
```

The workflow file can also be run directly with `python simple.py`.

You can also let jawm retrieve and run the public module without cloning it manually:

```bash
jawm jawm_demo//simple.py
```

Take a look at [jawm_demo](https://github.com/mpg-age-bioinformatics/jawm_demo) for more demos of jawm workflows.

## Developing your first jawm workflow

You can develop your first jawm workflow by:
```
jawm-dev init my_first_wf -s local
```

Test it (requires Docker):
```
cd jawm_my_first_wf
jawm my_first_wf.py -p ./yaml/docker.yaml
```

## Resources

[Read the Docs](https://bioinformatics.age.mpg.de/jawm/) for more information on how to create workflows with jawm.

Availabe workflows can be found [here (GitHub.com)](https://github.com/mpg-age-bioinformatics?q=jawm_&type=all&language=&sort=).

## Status

`jawm` is under active development.  
The API is stabilizing, but some features and interfaces may evolve before a stable release.

[![Version](https://img.shields.io/github/v/tag/mpg-age-bioinformatics/jawm?label=version&sort=semver)](https://github.com/mpg-age-bioinformatics/jawm/tags)

## Credits

The Bioinformatics Core Facility of the Max Planck Institute for Biology of Ageing, Cologne, Germany.


## Exported workflow tag provenance

JAWM writes `.jawm-source.json` in the exported workflow folder. This JSON
stamp records schema version 1, repository URL (without HTTPS credentials),
requested ref (such as `last-tag`), resolved ref (the actual tag), ref type and
the full commit SHA in the `commit` field. Commit verification, cache reuse and
export modification checks all use this stamp. Keep it with the workflow when
copying a run's `jawm_rnaseq/` snapshot to another machine.

`last-tag` chooses the most recently created tag; `latest-tag` chooses the highest
version-like tag. A tag is recorded only when the selected ref is a tag. Multiple
tags can share a commit, so the commit alone cannot recover which tag was requested.
Existing run folders must contain a valid JSON stamp to be reused for a remote
ref. Delete or rename older folders without the stamp and re-run to export them
with provenance. Old cache entries are refreshed from Git automatically.
Install the updated JAWM package on the machine running the analysis to generate
new stamps. The workflow itself does not need to parse or generate this file.
