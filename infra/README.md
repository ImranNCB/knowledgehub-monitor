# CS3 Azure Switzerland North starter (1 December 2026)

## Why this differs from the previous starter

Existing CS2 `rg-kh-app` and `vnet-kh-workload` are in `westeurope`, and the student's Azure for Students policy rejected new ACR/Log Analytics/ACA resources there. This template defaults to `switzerlandnorth`, but the user's tenant must still allow these resources in this region.

An ACA environment VNet integration **cannot use the West Europe subnet** when the environment is in Switzerland North. Therefore, the starter provisions a new Swiss VNet `vnet-kh-cs3-ch` (`10.22.0.0/16`) and dedicated ACA subnet `10.22.0.0/26`. These do not modify CS2 resources. Address overlap against any other external/on-prem network must be checked before future peering.

## Resources

- VNet + delegated ACA subnet in Switzerland North.
- Basic Azure Container Registry (costs money after deployment).
- Log Analytics workspace (usage-based charges).
- ACA workload-profiles environment with Consumption profile (no actual app yet).

**Not included:** the actual Container App, Entra ID, private cross-region peering/DNS, VPN, existing SQL integration and CI/CD. Those remain to be built. Environment `internal:false` does not expose a Container App because none is defined yet; access/security settings must be reviewed before creating one.

## Next steps on Windows (one at a time)

1. Extract this ZIP at `C:\Users\Kiro\knowledgehub-monitor`, replacing `infra/main.bicep` (keep a copy of the old one if needed).
2. From repository root run `az bicep build --file infra/main.bicep` to compile locally.
3. If clean, run `az deployment group what-if --resource-group rg-kh-app --template-file infra/main.bicep`, inspect the output for new resources and policy violations. **Do not deploy yet.**

Even though `rg-kh-app` is in West Europe, Azure allows regional resources inside a resource group whose metadata location is different, subject to your subscription policy.

Documentation: https://learn.microsoft.com/en-us/azure/container-apps/how-to-zone-redundancy and https://learn.microsoft.com/en-us/azure/container-apps/networking
