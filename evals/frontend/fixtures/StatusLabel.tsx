const labels = { preview: "预展", open: "展出中", closed: "已闭展" };

export function StatusLabel({ state }: { state: keyof typeof labels }) {
  return <span>{labels[state]}</span>;
}
