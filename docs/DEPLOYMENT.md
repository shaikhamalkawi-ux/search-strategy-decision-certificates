# Browser application deployment

Repository: https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates

`index.html` is the primary user interface. HTML/CSS/JavaScript run entirely in the browser; Python is reserved for scientific reproduction and independent certificate verification. No Python web server, authentication or backend service is necessary on GitHub Pages.

To deploy: Settings > Pages > Deploy from a branch > main > /docs > Save. The static entry point `docs/index.html` is byte-identical to the root `index.html`; `docs/.nojekyll` prevents template processing. Application address: https://shaikhamalkawi-ux.github.io/search-strategy-decision-certificates/ . Confirm the deployed artifact and a successful unauthenticated HTTPS request and guided-example/packet-export test before claiming live-browser verification in the paper.

The synthetic walkthrough is: Load and start example; use synthetic judgment twice (E=1, F=1); the expanded list is certified with regret zero and one remaining unknown record. Export the decision packet and verify it using `python reproduction/primary/decision_tool/tool/verify_packet.py <packet.json>`. The digest checks consistency, not truth of judgments. This demonstrates the conditional mathematical guarantee, not actual search recall or prospective human-time savings.

Official Pages instructions: https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site

The README links to the application and repository. The manuscript must distinguish published code and verified deployment from independent live-browser testing. Keep all private data and uncleared projections out of the repository. A permanent DOI and licence remain pending.

## Interface 1.1
The presentation and derived reports have been enhanced without changing `web/core.js` or the independent Python certificate verifier. `python web/build_html.py` creates both identical standalone HTML files. The frozen primary replay remains distinct from the browser application. Local browser checks and deployment checks are reported separately.
