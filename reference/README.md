# Local references

`source_manifest.json` lists original absolute source paths, preserved local copy paths, sizes and SHA-256 hashes. `working_copy_map.json` maps cleanly named copies to originals. Source files remain unchanged. `originals/`, `working/` and extracted `pdf_text/` are local and ignored by Git; no copyrighted PDF is staged. Recreate this placement from the supplied source folder before rerunning `scripts/source_audit.py`. The source folder was `../Dynamic_Systems_Reference_Files/`; both workspace grid versions were additionally preserved.

The user explicitly selected `grid_emissions_model.py` over `grid_emissions_model-2.py`. The root and reference-folder unsuffixed versions have identical content. `marker_inventory.json` includes literal markers even when they are explanatory climate bullets.
