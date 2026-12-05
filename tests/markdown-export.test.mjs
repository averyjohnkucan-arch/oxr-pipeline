import assert from "node:assert/strict";
import test from "node:test";
import { portableMarkdown } from "../oxr/server/demo/lib/markdown-export.js";

test("demo export embeds each crop once across pages and preserves code examples", async (t) => {
    const id = "a".repeat(32);
    const path = `/v1/demo/jobs/${id}/assets/block-${"b".repeat(32)}.png`;
    const figure = `![](${path})`;
    const table = `<table><tr><td><img src="${path}"></td></tr></table>`;
    const source = `${figure}\n\n\`\`\`markdown\n${figure}\n\`\`\`\n`;
    const pages = [
        { markdown: source, blocks: [
            { type: "Picture", start_line: 0, end_line: 1 },
            { type: "Code Block", start_line: 2, end_line: 5 }
        ] },
        { markdown: table + "\n", blocks: [{ type: "Table", start_line: 0, end_line: 1 }] }
    ];
    const bytes = Buffer.from("iVBORw0KGgo=", "base64");
    const fetch = t.mock.method(globalThis, "fetch", async (url) => {
        assert.equal(url, path);
        return new Response(bytes, { headers: { "Content-Type": "image/png" } });
    });
    const original = globalThis.FileReader;
    globalThis.FileReader = class {
        async readAsDataURL(blob) {
            this.result = `data:${blob.type};base64,${Buffer.from(await blob.arrayBuffer()).toString("base64")}`;
            this.onload();
        }
    };
    t.after(() => {
        if (original) globalThis.FileReader = original;
        else delete globalThis.FileReader;
    });
    const markdown = pages.map(page => page.markdown).join("\n\n");
    const data = "data:image/png;base64," + bytes.toString("base64");
    const result = await portableMarkdown(markdown, pages, id);
    assert.equal(result, source.replace(path, data) + "\n\n" + table.replace(path, data) + "\n");
    assert.equal(fetch.mock.callCount(), 1);

    fetch.mock.mockImplementation(() => Promise.resolve(new Response(null, { status: 404 })));
    await assert.rejects(portableMarkdown(markdown, pages, id), /unavailable/);
    assert.equal(await portableMarkdown("plain text", [], id), "plain text");
});
