# Plan: Remove the sim start script after it moves to marine_simulation (unh_marine_simulation#133)

## Issue

https://github.com/rolker/ben_project11/issues/39

## Context

`scripts/start_ben_sim.bash` and `scripts/ben_sim_env.bash` moved to marine_simulation (`ros2 run marine_simulation simulator.bash`, `simulator_env.bash` for joining; merged as rolker/unh_marine_simulation#134). ben_project11 still installs, tests and documents the copies, and `ben_core_launch.py` tells users to run them. Owner accepted all Issue Review actions (checkpoint on progress.md).

## Approach

1. **Delete the scripts** — `git rm scripts/start_ben_sim.bash scripts/ben_sim_env.bash` (the scripts directory then holds nothing).
2. **CMakeLists.txt** — remove the comment and the `install(PROGRAMS ...)` block (lines 8-11); it installs only these two files.
3. **package.xml** — drop the comment on line 40; keep `rmw_cyclonedds_cpp` exec_depend (the sim still runs on it; the warning names it).
4. **launch/ben_core_launch.py** — lines 69, 73, 79, 88, 166: name `ros2 run marine_simulation simulator.bash` (docstring/comment: "as simulator.bash starts it"). Keep the warning logic unchanged.
5. **test/test_launch_and_config.py**:
   - delete the script tests, from the `# The sim's scripts` header (line 450) to just before `# The RMW warning of ben_core_launch.py` (line 819), including `SCRIPTS`, `stub_environment`, `start_ben_sim` and the other helpers;
   - **keep `SIM_URI`** (defined at line 469, inside the deleted range, but used by the RMW-warning tests at 842, 843, 892, 896): move it to just before the RMW-warning section, with a comment that it is the URI marine_simulation's script sets;
   - change the assertions at 826 and 875 to `'ros2 run marine_simulation simulator.bash' in message`, and the comment at 896;
   - remove imports left unused (`signal`, `subprocess`, `time`; check `os`, `pathlib`, `sys` stay used) and trim the module docstring bullets (lines 40-62) about the scripts;
   - confirm with `python3 -m pyflakes` or `flake8` if present.
6. **README.md** — replace "Running the ben sim" and "Joining the sim" with a short section: run the sim with `ros2 run marine_simulation simulator.bash [launch arguments]` and join from other shells with `simulator_env.bash` (see marine_simulation's README / rolker/unh_marine_simulation#133), keeping the facts specific to this package: the `ben_core_launch.py` warning when the sim is not on `rmw_cyclonedds_cpp` with a loopback-only `CYCLONEDDS_URI`, and the Fast DDS/zenoh reasons (ben_project11#35, #36). Drop the description of what the script sets (now owned by marine_simulation).
7. **Verify** (no sim launch, nothing under ~/project11/rolling): `build.sh --parallel-workers 2` in the package worktree, then `test.sh --packages-select ben_project11` with a job count of 2. Then `grep -rn "start_ben_sim\|ben_sim_env"` outside `.agent/work-plans` must be empty.

## Files to Change

| File | Change |
|------|--------|
| `scripts/start_ben_sim.bash`, `scripts/ben_sim_env.bash` | Delete |
| `CMakeLists.txt` | Remove the install(PROGRAMS) block and its comment |
| `package.xml` | Drop the comment |
| `launch/ben_core_launch.py` | Five mentions name `ros2 run marine_simulation simulator.bash` |
| `test/test_launch_and_config.py` | Delete lines 450-819 except `SIM_URI`; update 3 mentions; prune imports and docstring |
| `README.md` | Point to marine_simulation; keep warning and RMW rationale |

## Prior Art

Nothing new is built. The scripts and their tests are moved in rolker/unh_marine_simulation#134; this removes the originals.

## Serves

none (the project states no goals file); removes a stopgap now living beside simulator_launch.py.

## Design Picture

No change to the design picture; the project keeps no design document.

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Only what's needed | Pure removal and renames; no new behavior. |
| Consequences | Every mention found by grep (launch file, tests, README, package.xml, CMake) is covered; old work plans (issue-35, issue-36) are history and stay. |

## ADR Compliance

| ADR | Triggered | How addressed |
|---|---|---|
| none | No | No architectural decision. |

## Consequences

| If we change... | Also update... | Included in plan? |
|---|---|---|
| Script install line | Script tests reading the installed files | Yes (step 5) |
| Warning text | Three test assertions | Yes (step 5) |
| Helpers in deleted range | `SIM_URI` used by remaining tests | Yes, kept |

## Open Questions

- None. Merge order is met (unh_marine_simulation#134 merged).

## Estimated Scope

Single PR.
