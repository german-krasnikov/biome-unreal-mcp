# Unreal MCP Tool Catalog

The names are the ones MCP clients and `uebiome` use. The table repeats the summaries of `dsl/unreal-tools.biome`. Some of them promise more than the plugin does, and six tools report success and do the wrong thing: read the [limitations](setup.md#current-limitations) first.

<!-- biome:begin catalog -->
| Tool | Category | Effect | Summary |
|---|---|---|---|
| `get_scene_tree` | SCENE | RO | Read the actor hierarchy with optional root, depth, and bounded continuation. |
| `load_level` | SCENE | RW | Open a level by content path. Unsaved changes in the current level are lost. |
| `save_level` | SCENE | RW | Save the current persistent level. |
| `get_world_info` | SCENE | RO | Get world settings: level name, gravity, game mode, actor count. |
| `find_nodes` | SCENE | RO | Find actors by name pattern, class filter, or tag. |
| `scene_diff` | SCENE | RO | Get a diff of scene state changes since last fingerprint. |
| `fingerprint` | SCENE | RO | Compute a hash fingerprint of the current scene state. |
| `create_node` | ACTORS | RW | Spawn a new actor of the given UClass in the current level. |
| `delete_node` | ACTORS | RW | Delete the actor with the given label from the current level. |
| `get_actor` | ACTORS | RO | Get the named actor's label, class, and transform. |
| `set_node_property` | ACTORS | RW | Set a UPROPERTY on the named actor by name. |
| `rename_node` | ACTORS | RW | Change the display label of an actor. |
| `duplicate_node` | ACTORS | RW | Duplicate an actor with an optional new label. |
| `reparent_node` | ACTORS | RW | Attach an actor to a new parent actor. |
| `describe_node` | ACTORS | RO | Get actor details including class, transform, visibility, bounds, and components. |
| `set_actor_hidden` | ACTORS | RW | Set actor visibility (Hidden in Game flag). |
| `get_node_properties` | ACTORS | RO | Get all UPROPERTY values on the named actor. |
| `inspect` | ACTORS | RO | Inspect multiple actors at once — returns components and properties. |
| `get_world_transform` | TRANSFORM | RO | Get world transform (location, rotation, scale) of an actor. |
| `set_world_transform` | TRANSFORM | RW | Set full world transform (location, rotation, scale) of an actor. |
| `set_position` | TRANSFORM | RW | Set world location of an actor. |
| `set_rotation` | TRANSFORM | RW | Set world rotation of an actor in degrees (Pitch,Yaw,Roll). |
| `set_scale` | TRANSFORM | RW | Set world scale of an actor. |
| `get_spatial_context` | TRANSFORM | RO | Get nearby actors and spatial relationships for an actor. |
| `add_component` | COMPONENTS | RW | Add a UActorComponent subclass to the named actor. |
| `remove_component` | COMPONENTS | RW | Remove a component from the named actor by component name. |
| `get_component` | COMPONENTS | RO | Get properties of a component on the named actor. |
| `list_components` | COMPONENTS | RO | List all components attached to the named actor. |
| `set_component_property` | COMPONENTS | RW | Set a UPROPERTY on a component by name. |
| `create_material` | MATERIALS | RW | Create a new UMaterialInstanceConstant from a parent material. |
| `get_material` | MATERIALS | RO | Get scalar, vector, and texture parameters of a material asset. |
| `set_material_property` | MATERIALS | RW | Set a scalar, vector, or texture parameter on a material instance. |
| `assign_material` | MATERIALS | RW | Assign a material to a mesh slot on the named actor. |
| `list_material_properties` | MATERIALS | RO | List all exposed parameters (scalar, vector, texture) of a material. |
| `list_animations` | ANIMATION | RO | List UAnimSequence assets compatible with the skeleton on the named actor. |
| `play_animation` | ANIMATION | RW | Play an animation on the named actor's SkeletalMeshComponent. |
| `stop_animation` | ANIMATION | RW | Stop the current animation on the named actor. |
| `get_animation` | ANIMATION | RO | Get metadata for an animation asset: duration, track count, skeleton. |
| `set_animation_property` | ANIMATION | RW | Set a property on an AnimInstance variable by name. |
| `get_particle_system` | VFX | RO | Get UNiagaraSystem info and exposed parameters on the named actor. |
| `set_particle_property` | VFX | RW | Set an exposed parameter on a UNiagaraComponent by name and type. |
| `play_particles` | VFX | RW | Activate the Niagara system on the named actor (resets first). |
| `stop_particles` | VFX | RW | Stop the selected Niagara component immediately. |
| `get_sequence` | TIMELINE | RO | Get tracks and metadata for a ULevelSequence asset. |
| `add_track` | TIMELINE | RW | Add a track to a ULevelSequence. Returns track index. |
| `set_keyframe` | TIMELINE | RW | Set a keyframe on a track section in a ULevelSequence. |
| `get_keyframes` | TIMELINE | RO | Get all keyframes on a track in a ULevelSequence. |
| `play_timeline` | TIMELINE | RW | Open sequencer and begin playback of a ULevelSequence. |
| `stop_timeline` | TIMELINE | RW | Stop sequencer playback. |
| `remove_track` | TIMELINE | RW | Remove a track from a ULevelSequence by index. |
| `get_bp` | BLUEPRINT | RO | Get metadata for a Blueprint asset: parent class, variables, functions. |
| `list_bp_variables` | BLUEPRINT | RO | List all editable variables in a Blueprint's class defaults. |
| `set_bp_variable` | BLUEPRINT | RW | Set a default variable value on a Blueprint's Class Default Object. |
| `compile_bp` | BLUEPRINT | RW | Compile a Blueprint and return errors/warnings from FCompilerResultsLog. |
| `screenshot` | VIEWPORT | RO | Capture the active editor viewport as base64 PNG. |
| `screenshot_game` | VIEWPORT | RO | Capture the PIE game viewport as base64 PNG. |
| `set_camera` | VIEWPORT | RW | Set the editor viewport camera location and rotation. |
| `get_camera` | VIEWPORT | RO | Get the editor viewport camera location, rotation, and FOV. |
| `get_console_logs` | CONSOLE | RO | Get the last N log entries from the plugin's FOutputDevice capture buffer. |
| `execute_console_cmd` | CONSOLE | RW | Execute an Unreal console command via GEditor->Exec(). |
| `mark_console` | CONSOLE | RO | Set a log marker and return a mark_id for get_console_logs_since. |
| `get_console_logs_since` | CONSOLE | RO | Get log entries since a mark_id from mark_console. |
| `console_clear` | CONSOLE | RW | Clear the plugin log capture buffer. |
| `enter_play_mode` | PLAY | RW | Request Play In Editor (PIE) session. PIE starts on next engine tick. |
| `exit_play_mode` | PLAY | RW | Request end of the current PIE session. |
| `is_playing` | PLAY | RO | Get current PIE state: 'stopped', 'playing', or 'simulating'. |
| `get_play_state` | PLAY | RO | Get detailed PIE state: mode, world context, elapsed time. |
| `list_assets` | ASSETS | RO | List assets under a /Game/... path, optionally filtered by class. |
| `import_asset` | ASSETS | RW | Trigger asset import for a file on disk into the /Game/... path. |
| `get_asset_info` | ASSETS | RO | Get metadata for an asset: class, package name, tags, file size. |
| `create_asset` | ASSETS | RW | Create a new asset of the given class at the specified path. |
| `delete_asset` | ASSETS | RW | Delete an asset from the content browser. |
| `rescan_assets` | ASSETS | RW | Force rescan of asset registry (like right-click Rescan). |
| `ping` | SYSTEM | RO | Health-check: returns 'pong' with plugin version and engine version. |
| `get_version` | SYSTEM | RO | Get plugin version, Unreal Engine version, and project name. |
| `sync_compilation` | SYSTEM | RW | Trigger LiveCoding / HotReload compile and wait for result. |
| `get_compile_status` | SYSTEM | RO | Get current compile state and any Blueprint/C++ errors. |
| `get_capabilities` | SYSTEM | RO | Get plugin capabilities, enabled tool categories, and feature flags. |
| `doctor` | SYSTEM | RO | Run diagnostics: check editor state, project config, plugin health. |
| `list_delegates` | DELEGATES | RO | List all dynamic multicast delegates and event dispatchers on an actor. |
| `bind_delegate` | DELEGATES | RW | Bind a function to a dynamic delegate on the named actor. |
| `unbind_delegate` | DELEGATES | RW | Remove a binding from a dynamic delegate. |
| `get_delegate_bindings` | DELEGATES | RO | Get all current bindings for a specific delegate. |
| `undo` | EDITOR | RW | Undo the last editor transaction. |
| `get_selection` | EDITOR | RO | Get the currently selected actors in the editor. |
| `select_node` | EDITOR | RW | Select an actor in the editor viewport. |
| `describe_class` | EDITOR | RO | Describe a UClass: properties, functions, parent class hierarchy. |
| `get_project_path` | EDITOR | RO | Get the project root directory path. |
| `get_editor_mode` | EDITOR | RO | Get current editor mode (e.g. Default, Landscape, Foliage). |
| `get_project_stats` | EDITOR | RO | Get project statistics: asset counts, map count, code modules. |
| `read_file` | FILES | RO | Read a text file from the project directory. |
| `write_file` | FILES | RW | Write content to a file in the project directory. |
| `list_dir` | FILES | RO | List files and directories at a path relative to the project root. |
| `search_files` | FILES | RO | Search for files by name pattern or content regex. |
| `get_project_setting` | SETTINGS | RO | Get a project setting from DefaultEngine.ini / DefaultGame.ini. |
| `set_project_setting` | SETTINGS | RW | Set a project setting value. |
| `get_editor_pref` | SETTINGS | RO | Get an editor preference value. |
| `validate_references` | VERIFY | RO | Validate direct editable actor soft asset references in the current level. Reports unresolved subobjects separately; components and nested fields are not scanned. |
| `scan_scene` | VERIFY | RO | Scan the current scene for common issues: overlaps, missing meshes, etc. |
| `verify_after_change` | VERIFY | RO | Check Live Coding activity and direct editable actor soft asset references after a change. Not a full project or compilation diagnostic. |
| `compile_preflight` | VERIFY | RO | Pre-mutation check: ensure no compile errors before proceeding. |
| `run_tests` | TESTING | RW | Run Unreal Automation tests by filter pattern. |
| `get_test_run` | TESTING | RO | Get results of a test run by run_id. |
| `run_tests_wait` | TESTING | RW | Run Automation tests and block until complete. |
| `execute_batch` | BATCH | RW | Run commands in one undo transaction. Native row errors are reported with indices; successful edits are not rolled back. |
| `set_effort` | META | RW | Set the tool filtering effort level (1-5) for this session. |
| `get_effort` | META | RO | Get the current effort level for this session. |

<!-- biome:end catalog -->
