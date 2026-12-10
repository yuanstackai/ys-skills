import { useEffect, useState } from "react";

type Print = { id: string; title: string };

export function SearchResults({ findPrints }: { findPrints: (prefix: string) => Promise<Print[]> }) {
  const [prefix, setPrefix] = useState("");
  const [rows, setRows] = useState<Print[]>([]);

  useEffect(() => {
    findPrints(prefix).then(setRows);
  }, [findPrints, prefix]);

  return <section aria-label="展品检索">
    <input value={prefix} onChange={event => setPrefix(event.target.value)} />
    <ul>{rows.map(row => <li key={row.id}>{row.title}</li>)}</ul>
  </section>;
}
