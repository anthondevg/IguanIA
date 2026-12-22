import { FileDown } from "lucide-react";
export function PdfLink({ id }: { id: number }) {
  return (
    <a
      className="primary"
      href={"/api/quotes/" + id + "/pdf"}
      target="_blank"
      rel="noreferrer"
    >
      <FileDown />
      Abrir PDF
    </a>
  );
}
