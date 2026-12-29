import { AskResponse } from "../lib/api";

export default function Answer({ response }: { response: AskResponse }) {
  const { found, answer, sources, passages, dropped_sources } = response;

  return (
    <div className="mt-4 space-y-3">
      <div
        className={`rounded border p-3 ${found ? "border-gray-300" : "border-amber-400 bg-amber-50"}`}
      >
        {!found && <p className="text-sm font-semibold text-amber-800">No proof, no answer</p>}
        <p className="whitespace-pre-wrap">{answer}</p>
      </div>

      {sources.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold">Sources</h3>
          <ul className="mt-1 space-y-2">
            {sources.map((source, index) => (
              <li key={index} className="border-l-4 border-gray-300 pl-3">
                <p className="break-all text-sm text-gray-600">
                  {source.file_name}, page {source.page}
                </p>
                <blockquote className="whitespace-pre-wrap break-words">“{source.quote}”</blockquote>
              </li>
            ))}
          </ul>
        </div>
      )}

      {dropped_sources > 0 && (
        <p className="text-sm text-amber-800">
          {dropped_sources} source(s) were left out because the quote could not be found.
        </p>
      )}

      {passages.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer text-gray-600">
            Retrieved passages ({passages.length})
          </summary>
          <p className="mt-1 text-gray-500">Lower distance means closer to the question.</p>
          <ul className="mt-2 space-y-3">
            {passages.map((passage) => (
              <li key={passage.chunk_id}>
                <p className="break-all font-medium">
                  {passage.file_name}, page {passage.page} · distance {passage.distance.toFixed(3)}
                </p>
                <p className="whitespace-pre-wrap break-words text-gray-600">{passage.text}</p>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
