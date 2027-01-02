# Cross-system impact

Keep `workflow/systems.json` next to the workflow. It starts empty for a new game. Add a system when real code, data, content or integration gives it an owner. Keep the inventory narrow enough to explain why a change matters to the player.

```json
{
  "systems": {
    "inventory": {"paths": ["src/inventory", "assets/items"], "checks": ["inventory-test"]},
    "shops": {"paths": ["src/shops"], "checks": ["shop-playtest"]}
  },
  "relationships": [
    {
      "source": "inventory",
      "target": "shops",
      "reason": "Purchasing uses the inventory capacity check and refreshes the shop display"
    }
  ],
  "globalInputs": ["config/shared"]
}
```

A path names one file or a directory and uses forward slashes. Each check names an existing studio command or pipeline. The analysis expands pipelines, removes duplicate checks and follows the order in `verify` where possible. Keep prerequisites and consumers in the reason for each edge. Use different reasons when the same systems share distinct runtime contracts.

If local Nx is present, the workflow reads its current project graph and reverses native dependency arrows to show who consumes each upstream system. Use the same ID as an Nx project to attach studio checks to that project's inferred paths. Declare additional relationships for events, shared persistence, scenes, visual and audio feedback, data references and other connections that static imports cannot see. Add relevant data, tests, asset metadata and configuration to existing system paths. Use `globalInputs` for shared inputs that justify checking the whole project.

The workflow compares the selected Git baseline with HEAD, the index and the working tree. It includes both sides of renames, deletes and untracked files Git considers relevant. It keeps layer-level changes even when one edit cancels another. Direct owners seed the downstream traversal. Circular relationships are allowed. Changed global inputs, unmapped files, affected systems without checks, and an unavailable configured Nx graph select all configured checks. An unmapped path is a cue to refine the inventory if its ownership is known. Git-ignored inputs and internal submodule changes require their own validation when they affect the player.

The checklist uses the same runner and report format as the studio CLI. Fresh means the command passed in this validation. Missing and failed checks block submission. Checks skipped after a failure retain their reason. A changed input fingerprint invalidates the result. Commands that invoke Nx may use its native cache. Configure target inputs, runtime and environment dependencies and outputs in Nx. The impact runner itself executes its selected commands afresh. An automated pass is runtime evidence only when the selected checks actually launch the game and exercise the intended player behavior. Record what a player does, feels and decides during the integrated playtest.
