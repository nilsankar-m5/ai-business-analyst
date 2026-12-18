import { readFile } from "node:fs/promises";
import { join } from "node:path";

const documents = new Map([
  ["license", "LICENSE"],
  ["third-party-notices", "THIRD-PARTY-NOTICES.md"],
]);

export const dynamic = "force-static";
export const dynamicParams = false;

export function generateStaticParams() {
  return Array.from(documents.keys(), document => ({ document }));
}

export async function GET(_request, { params }) {
  const { document } = await params;
  const filename = documents.get(document);
  if (!filename) return new Response("Document not found.", { status: 404 });

  const contents = await readFile(join(process.cwd(), "..", filename), "utf8");
  return new Response(contents, {
    headers: { "Content-Type": "text/plain; charset=utf-8", "X-Content-Type-Options": "nosniff" },
  });
}
