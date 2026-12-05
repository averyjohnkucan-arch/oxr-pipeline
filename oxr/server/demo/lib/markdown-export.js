import { dataURL } from "./layout-export.js";

const cropBlocks = new Set(["Picture", "Table", "Chemical Structure"]);
const imageReference = /(!\[[^\]\n]*\]\(|<img\b[^>\n]*?\bsrc=["'])(\/v1\/demo\/jobs\/[a-f0-9]{32}\/assets\/block-[a-f0-9]{32}\.png)(?=[)"'])/gi;

async function embedCrops(line, prefix, images, signal) {
    for (const [, , path] of line.matchAll(imageReference)) {
        if (!path.startsWith(prefix) || images.has(path)) continue;
        const response = await fetch(path, { signal, mode: "same-origin", redirect: "error" });
        if (!response.ok) throw new Error("The figure is unavailable. Upload the document again if its job expired.");
        const blob = await response.blob();
        if (blob.type !== "image/png") throw new Error("Expected a PNG from the figure endpoint.");
        images.set(path, await dataURL(blob));
    }
    return line.replace(imageReference, (original, markup, path) =>
        images.has(path) ? markup + images.get(path) : original);
}

/** Embed generated crops while leaving the source of all other blocks intact. */
export async function portableMarkdown(markdown, pages, jobId, signal) {
    const prefix = `/v1/demo/jobs/${jobId}/assets/`;
    if (!markdown.includes(prefix)) return markdown;
    const lines = markdown.split("\n");
    const images = new Map();
    let pageStart = 0;
    for (const page of pages) {
        for (const block of page.blocks || []) {
            if (!cropBlocks.has(block.type) || !Number.isInteger(block.start_line) || !Number.isInteger(block.end_line)) continue;
            for (let index = pageStart + block.start_line; index < pageStart + block.end_line; index++) {
                lines[index] = await embedCrops(lines[index], prefix, images, signal);
            }
        }
        // The document assembler inserts two newlines between successive pages.
        pageStart += (page.markdown || "").split("\n").length + 1;
    }
    return lines.join("\n");
}
