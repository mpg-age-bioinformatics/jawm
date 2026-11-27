# `jawm` Base Tests with `base_test.py`

This script (`base_test.py`) can validate the core functionalities of **jawm (Just Another Workflow Manager)** across multiple execution backends: **local**, **Slurm**, and **Kubernetes**.

Git action on every commit runs and validate for the local backend. Utilizing the `jawm` command, the base tests can be executed with different **manager**.

CI also runs the CLI regression suite from `cli_regression_test.py` and local Git
provenance checks from `source_provenance_test.py`. Run the latter with
`python3 test/source_provenance_test.py`; it checks JSON stamps, cache refresh,
ref verification, and modification warnings without remote services.

## `local` Execution

From `cd test`, simply run the following:
```
jawm base_test.py
```

## `slurm` Execution
Run with:
```
jawm base_test.py -p parameters/slurm.yaml
```
`parameters/slurm.yaml` contains only the basic parameters. You can update the `yaml` based on the system, if required.

## `kubernetes` Execution
Create a `namespace` to execute the tests (namespace `jawm` based on the `yaml` file's value).
```
kubectl create namespace jawm >/dev/null 2>&1 || true
```

Run the script with:
```
jawm base_test.py -p parameters/k8.yaml
```
`parameters/k8.yaml` contains only the basic parameters. You can update the `yaml` based on the system, if required.

## `docker` Execution (manager: `local`)
Run with:
```
jawm base_test.py -p parameters/docker.yaml
```

## `apptainer` Execution (manager: `slurm`)
Run with:
```
jawm base_test.py -p parameters/apptainer.yaml
```

## Outcome
If all test cases passed, there would be a summary similar to the followings.
```
===== TEST SUMMARY =====
✅ Passed: 50
❌ Failed: 0
🎉 All tests passed!
```

## Cleanup

By default, the `base_test.py` cleans up the created directories/files at the end (default empty logs folder may still be there).  Can comment out the `Cleanup created directories` portion to keep the logs.
