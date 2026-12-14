# AI Business Analyst Home Generator

This local development plugin creates one editable 1440 × 900 Home frame and an adjacent component library on the active Figma Design page.

## Register and run in Figma Desktop

1. Open **AI Business Analyst — UI Design** in Figma Desktop with edit access. Activate the page where Home should appear.
2. Open the Figma menu and choose **Plugins → Development → New Plugin…**. Choose **Figma Design** if prompted, enter a temporary name, choose the **Run once** template, and save the scaffold in a separate folder. Open its generated `manifest.json` and copy the `id` string. Figma assigns this ID.
3. In this repository, open [manifest.json](manifest.json). Replace only `REPLACE_WITH_FIGMA_GENERATED_ID` with that exact ID, keeping the quotes. Keep [code.js](code.js) beside the manifest.
4. If the scaffold was registered automatically, you can keep that registration and copy the configured manifest and code.js into the scaffold folder, replacing the generated files. Reopen the design file and skip step 5. If you prefer to run directly from the repository and Figma rejects a duplicate registration, go to **Plugins → Manage plugins**, select **Development**, and remove only the temporary scaffold registration before retrying step 5.
5. Choose **Plugins → Development → Import new plugin from manifest…** and select this repository's `design/figma-plugin/manifest.json`.
6. Choose **Plugins → Development → AI Business Analyst — Home Generator**. Figma should select and zoom to the Home frame after generation.

[Figma development setup](https://help.figma.com/hc/en-us/articles/360042786733-Create-a-classic-plugin-for-development) · [Manage local plugins](https://help.figma.com/hc/en-us/articles/360042293714-Manage-classic-plugins-as-a-developer) · [Manifest fields](https://developers.figma.com/docs/plugins/manifest/)

## Review in Figma

- Confirm that Home measures 1440 × 900 and that the component library sits outside the screen.
- Inspect text, vector icons, Auto Layout groups, and the Sidebar and Header instances. Check the design at 100% for clipped text and overlap, including after a font fallback.
- Run the same registration again on the same page. It should select the existing Home without creating a second screen. Repeat on another page only if you want a separate copy.
- If you remove Home and rerun it on that page, the generator uses the existing library. Keep its four named master components available for regeneration.
- Compare the visible labels and illustrative values with the [design specification](../design-specification.md).

If import fails, confirm the ID came from Figma and the two plugin files are adjacent. If generation fails, open the Figma development console and review the error. Font loading tries Inter, Roboto, then Arial.
