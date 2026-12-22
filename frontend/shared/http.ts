import type { ZodType } from "zod";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

export async function request<T>(
  path: string,
  schema: ZodType<T>,
  body?: unknown,
): Promise<T> {
  const options: RequestInit = {};
  if (body !== undefined) {
    options.method = "POST";
    if (body instanceof FormData) options.body = body;
    else {
      options.headers = { "Content-Type": "application/json" };
      options.body = JSON.stringify(body);
    }
  }
  const response = await fetch("/api/" + path, options);
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const message =
      typeof data?.detail === "string"
        ? data.detail
        : "No se pudo completar la solicitud. Revisa los datos e intenta de nuevo.";
    throw new ApiError(message, response.status);
  }
  const result = schema.safeParse(data);
  if (!result.success)
    throw new Error("Respuesta inesperada del servidor. Recarga la página.");
  return result.data;
}
