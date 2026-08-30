# Agentic AI Object-Goal Navigation Project

---

## Overall Project

**What is it:**
- An AI agent (LLM, run locally via Ollama) is the "brain" of the project.
- The agent talks to the user in plain English and decides everything on its own — whether to scan, whether to ask a question, or whether to move.
- No fixed script controlling steps — the agent reasons and picks the next action itself.
- The agent has memory (remembers what it has seen) and a diary/log (records every decision).
- The agent uses a small toolbox: look around, list objects, move, ask user, check status.
- 90% of the project focus = the agent's reasoning. 10% = the simple simulated backend (camera, detection, navigation) that the agent calls as tools.

**What has to be done overall:**
- Build the Agent Brain (ReAct-style Thought → Action → Observation loop).
- Build the Toolbox (tool schemas the agent can call).
- Build the Navigation part (map, localize, plan, move) — Madhan's part.
- Build the Hazard Detection part (camera + object/hazard detection) — Gowthami's part.
- Connect everything so the agent can call both parts as tools.
- Keep reasoning-trace logs for every decision.
- Test end-to-end: user gives a goal → agent scans → detects → decides → navigates → succeeds/asks/retries.

**Approach:**
- Build each side (Navigation, Hazard Detection) as independent, testable modules first.
- Expose each module's functions as "tools" with clear input/output schemas.
- Plug both into the Agent Brain last, once both sides are stable.
- No hardware, no ROS2, no Gazebo — everything simulated in pure Python.

---

## Madhan's Part

**1. What has been done now:**
- Rebuilding the full ROS2 **Nav2** stack in pure Python (no ROS2, Windows-based).
- Completed packages (clean imports verified):
  - **nav2_common** — logging, params, QoS, process launcher
  - **nav2_msgs** — all action/service message types
  - **nav2_util** — lifecycle node, geometry, robot, occupancy grid utils
  - **nav2_core** — plugin interfaces, TF2 transform tree, pub/sub bus
  - **nav2_costmap_2d** *(partial)* — Costmap2D, StaticLayer, ObstacleLayer, InflationLayer, VoxelLayer, RangeSensorLayer, DenoiseLayer, LayeredCostmap
- Files zipped and shared after every completed package.

**2. What is the overall thing:**
- Handle the full navigation side of the project — autonomous navigation, obstacle avoidance, localization, path planning, and movement control for the simulated robot.
- Build a complete, full-fidelity Nav2 navigation stack in pure Python for Windows (no ROS2 dependency) to power all of this.
- This stack will act as the "movement" tool the Agent Brain calls to actually navigate the simulated robot toward a goal object, avoiding obstacles along the way.

**3. What has to be done:**
- Finish **nav2_costmap_2d**
- **nav2_map_server**
- **nav2_amcl** (localization)
- **nav2_planner** (NavFn, SmacPlanner 2D/Hybrid-A*, ThetaStar)
- **nav2_controller** (DWB, RegulatedPurePursuit, MPPI, etc.)
- **nav2_smoother**
- **nav2_velocity_smoother**
- **nav2_collision_monitor**
- **nav2_behavior_tree**
- **nav2_bt_navigator**
- **nav2_waypoint_follower**
- **nav2_lifecycle_manager**
- **nav2_docking**
- **nav2_route**
- **nav2_bringup**
- Web UI frontend (Flask/SocketIO, replacing RViz)
- Create the simulated robot (virtual robot state, geometry, movement)
- Do a complete, full navigation run end-to-end and check/verify it works

---

## Gowthami's Part

**1. What has been done now:**


**2. What is the overall thing:**
- Handle the hazard detection part of the project — camera input and object/hazard detection, which the Agent Brain will use as its "look around / list objects" tools.

**3. What has to be done:**
