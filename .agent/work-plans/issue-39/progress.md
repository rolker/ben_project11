---
issue: 39
---

# Issue #39 — Remove the sim start script after it moves to marine_simulation (unh_marine_simulation#133)

## Issue Review
**Status**: complete
**When**: 2026-12-07 13:00 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)

**Issue**: #39

### Scope Assessment

**Well-scoped?** Yes. Pure deletion plus one message change, one PR. The move merged (unh_marine_simulation#134, 2026-12-07 17:54Z), so the "merge after" condition is met.
**Right repo?** Yes. ben_project11 owns the files being removed.
**Serves**: none stated in the project (no goals file consulted); it removes a stopgap that now lives beside simulator_launch.py in marine_simulation.
**Design picture?** No change.
**Dependencies**: unh_marine_simulation#133/#134 (merged). Nothing waits on this.

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| Only what's needed | OK | Removes a duplicate of the script that now lives in marine_simulation. |
| Consequences (also update) | Action needed | The issue names launch/ben_core_launch.py lines 79 and 88 only. The name also appears at lines 69, 73 and 166 (docstring, comment) and in tests at test/test_launch_and_config.py lines 826 and 875 (`'start_ben_sim.bash' in message`) and the comment at 896; all must name `ros2 run marine_simulation simulator.bash` (or drop the name in comments). |
| Consequences (also update) | Action needed | README.md references the script at lines 12 and 62 (`ros2 run ben_project11 start_ben_sim.bash`, `ben_sim_env.bash`); package.xml line 40 has a comment; CMakeLists.txt line 10 has the install line. Rewrite the README to point to marine_simulation. |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| none | No | No architectural decision involved. |

### Consequences

- Script tests are test/test_launch_and_config.py lines 450-819 (`SCRIPTS` list and the section after it); RMW-warning tests from 820 stay. After deleting, check that imports and helpers used only by the script tests are removed, and that those the remaining tests use stay.
- Old work plans under .agent/work-plans/issue-35 and issue-36 mention the scripts; they are history and are left alone.

### Recommendations

- Delete scripts/start_ben_sim.bash, scripts/ben_sim_env.bash and the `install(PROGRAMS ...)` line in CMakeLists.txt (check the line also installs nothing else).
- Delete the script tests (lines 450-819 of test/test_launch_and_config.py), then remove imports and helpers left unused.
- In launch/ben_core_launch.py change lines 69, 73, 79, 88 and 166 to name `ros2 run marine_simulation simulator.bash`, and update the tests at lines 826, 875 and 896 to assert that string.
- Drop the package.xml comment (line 40) and the README sections about the script (lines 12, 62), pointing to marine_simulation.
- Run the remaining test file and a build with at most 2 jobs; never launch the simulator.


### Actions
- [ ] The issue names launch/ben_core_launch.py lines 79 and 88 only. The name also appears at lines 69, 73 and 166 (docstring, comment) and in tests at test/test_launch_and_config.py lines 826 and 875 (`'start_ben_sim.bash' in message`) and the comment at 896; all must name `ros2 run marine_simulation simulator.bash` (or drop the name in comments). 
- [ ] README.md references the script at lines 12 and 62 (`ros2 run ben_project11 start_ben_sim.bash`, `ben_sim_env.bash`); package.xml line 40 has a comment; CMakeLists.txt line 10 has the install line. Rewrite the README to point to marine_simulation. 
- [ ] Delete scripts/start_ben_sim.bash, scripts/ben_sim_env.bash and the `install(PROGRAMS ...)` line in CMakeLists.txt (check the line also installs nothing else).
- [ ] Delete the script tests (lines 450-819 of test/test_launch_and_config.py), then remove imports and helpers left unused.
- [ ] In launch/ben_core_launch.py change lines 69, 73, 79, 88 and 166 to name `ros2 run marine_simulation simulator.bash`, and update the tests at lines 826, 875 and 896 to assert that string.
- [ ] Drop the package.xml comment (line 40) and the README sections about the script (lines 12, 62), pointing to marine_simulation.
- [ ] Run the remaining test file and a build with at most 2 jobs; never launch the simulator.

## Checkpoint
**Status**: complete
**When**: 2026-12-07 13:49 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: issue-actions
**Decision**: proceed

Owner chose "Accept, plan next" for the Issue Review's Actions (rename every start_ben_sim.bash mention in ben_core_launch.py and its tests to ros2 run marine_simulation simulator.bash; README, package.xml comment, CMake install line; delete both scripts; delete script tests 450-819 and unused helpers, keep the RMW-warning tests; build and test with at most 2 jobs, no sim launch).

## Plan Authored
**Status**: complete
**When**: 2026-12-07 14:05 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-39/plan.md` at `8a6ff46`

Seven steps: delete both scripts, the CMake install block and the package.xml comment; point ben_core_launch.py (five mentions) and its three test assertions at `ros2 run marine_simulation simulator.bash`; delete the script tests (lines 450-819) but keep `SIM_URI`, which the RMW-warning tests use; prune unused imports and docstring; rewrite the README to point to marine_simulation; build and test with 2 jobs, never launching the sim. No open questions.
