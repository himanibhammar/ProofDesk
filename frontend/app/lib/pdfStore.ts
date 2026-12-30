// Copies of uploaded PDFs, kept in this browser's IndexedDB so they can be previewed.
// The backend does not keep the files. Nothing else in the app depends on these copies.

const DATABASE = "proofdesk";
const STORE = "pdfs";

let opening: Promise<IDBDatabase> | null = null;

function openDatabase(): Promise<IDBDatabase> {
  opening ??= new Promise<IDBDatabase>((resolve, reject) => {
    const request = indexedDB.open(DATABASE, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  }).catch((error) => {
    opening = null; // try again next time
    throw error;
  });
  return opening;
}

/** Run one request in its own transaction and return its result once it is committed. */
async function inStore<T>(
  mode: IDBTransactionMode,
  action: (store: IDBObjectStore) => IDBRequest<T>,
): Promise<T> {
  const database = await openDatabase();
  return new Promise<T>((resolve, reject) => {
    const transaction = database.transaction(STORE, mode);
    const request = action(transaction.objectStore(STORE));
    transaction.oncomplete = () => resolve(request.result);
    transaction.onabort = () => reject(transaction.error);
  });
}

/** Never fails: if the browser cannot store the file, there is just no preview. */
export async function savePdf(documentId: string, file: Blob): Promise<void> {
  // Always stored as a PDF, so a file posing as one can never be opened as a web page.
  const copy = new Blob([file], { type: "application/pdf" });
  await inStore("readwrite", (store) => store.put(copy, documentId)).catch(() => {});
}

/** Never fails either. */
export async function deletePdf(documentId: string): Promise<void> {
  await inStore("readwrite", (store) => store.delete(documentId)).catch(() => {});
}

/** Remove every copy, when the user signs out. */
export async function clearPdfs(): Promise<void> {
  await inStore("readwrite", (store) => store.clear()).catch(() => {});
}

/** The saved copy, or undefined if there is none. Throws if storage cannot be used. */
export function getPdf(documentId: string): Promise<Blob | undefined> {
  return inStore<Blob | undefined>("readonly", (store) => store.get(documentId));
}
