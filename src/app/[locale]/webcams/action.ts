"use server";

import { saveNewWebcam } from "@/features/webcams/api/createWebcam";
import { WebcamApiError } from "@/features/webcams/api/webcamApi";

import { CreateWebcamInputs, createWebcamSchema } from "./schema";
import { WebcamFormState } from "./types";

export async function createWebcam(
  _prevState: WebcamFormState,
  formData: FormData,
): Promise<WebcamFormState> {
  const rawData = Object.fromEntries(formData.entries());

  const parsed = createWebcamSchema.safeParse(rawData);
  const errors: Record<string, string[]> =
    parsed.error?.flatten().fieldErrors ?? {};

  if (!parsed.success) {
    return {
      createWebcamForm: formData,
      errors: errors,
    };
  }

  const data: CreateWebcamInputs = {
    ...parsed.data,
  };

  try {
    await saveNewWebcam(data);
  } catch (error) {
    if (error instanceof WebcamApiError && error.status === 409) {
      const field =
        typeof error.detail === "object" &&
        error.detail !== null &&
        "detail" in error.detail
          ? error.detail.detail
          : undefined;
      const duplicateField =
        typeof field === "object" &&
        field !== null &&
        "field" in field &&
        (field.field === "name" || field.field === "url")
          ? field.field
          : undefined;

      return {
        createWebcamForm: formData,
        errors: duplicateField
          ? {
              [duplicateField]: [
                duplicateField === "name"
                  ? "webcamCreation.errorMessage.nameNotUnique"
                  : "webcamCreation.errorMessage.urlNotUnique",
              ],
            }
          : {},
        formError: duplicateField
          ? undefined
          : "webcamCreation.errorMessage.duplicate",
      };
    }

    if (error instanceof WebcamApiError && error.status === 422) {
      return {
        createWebcamForm: formData,
        errors: {},
        formError: "webcamCreation.errorMessage.invalidSubmission",
      };
    }

    throw error;
  }

  return { success: true };
}
