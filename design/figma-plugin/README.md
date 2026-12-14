# AI Business Analyst Figma Generator

The existing development plugin generates the editable Home, component library, 11 additional application screens and two representative states. Every application frame is 1440 × 900. The menu entry retains its original name, **AI Business Analyst — Home Generator**.

## Update the existing Figma Desktop registration

1. Locate the folder used by the approved M2 registration. If you used the original Figma scaffold folder to resolve the M2 TypeScript error, use that same folder.
2. If the registration points to the repository’s `design/figma-plugin/` folder, the updated files are already in place. Otherwise copy this folder’s [code.js](code.js) and [manifest.json](manifest.json) into the existing registration folder, replacing the matching files. Keep them together and retain the existing manifest ID. The entry point is `code.js`.
3. Quit and reopen Figma Desktop so it reloads the local entry point. Open **AI Business Analyst — UI Design** with edit access and activate the page containing the approved Home and library.
4. Run **Plugins → Development → AI Business Analyst — Home Generator**. Review the new screens in rows to the right of the existing canvas. The plugin selects the first generated screen.
5. If the existing development entry is absent, choose **Plugins → Development → Import new plugin from manifest…** and select the existing plugin’s updated manifest. Then run the same menu entry.

[Figma development plugin setup](https://help.figma.com/hc/en-us/articles/360042786733-Create-a-classic-plugin-for-development)

## Review in Figma

- Confirm the existing Home and library preserve their edits. Inspect Sidebar and Header instances on new screens and compare them with the approved exports.
- Review the 13 new frames at 100%. Check native text and vector editability, alignment, table columns, chart labels and any font fallback.
- Verify Data Quality presents approval before applying transformations to a derived copy. Confirm the AI Consultant depicts an insufficient-data reply and the connection state shows both providers with a masked key.
- Run again on the same page. The completion message should report that the screens exist and the canvas should keep the same set of frames.
- For a regeneration check, use a disposable copy of the page. Remove one generated M3 frame and rerun. The replacement appears to the right of existing canvas content.
- If execution fails, check the local manifest entry point and the Figma development console. Inter loads first, followed by Roboto or Arial if necessary.

See the [design specification](../design-specification.md) for screen inventory and sample data definitions.
