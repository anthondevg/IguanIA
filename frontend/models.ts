export type Product = { sku: string; name: string; cents: number };
export type Line = { raw: string; qty: number; options: string[]; sku: string };
export type SavedQuote = {
  id: number;
  customer: string;
  created: string;
  total: number;
  items: (Product & { qty: number })[];
};

export type Draft = {
  customer: string;
  lines: Line[];
  messages: string[];
  approved: number;
  review: boolean;
};
export type RunTask = (task: () => Promise<void>) => Promise<void>;
