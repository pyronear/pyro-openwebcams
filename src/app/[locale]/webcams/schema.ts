import { z } from "zod";

export const createWebcamSchema = z.object({
  name: z.string().trim().min(1, "webcamCreation.errorMessage.fieldRequired"),

  url: z.url("webcamCreation.errorMessage.urlInvalid"),

  angleOfView: z.coerce
    .number()
    .positive("webcamCreation.errorMessage.angleOfViewPositive"),

  latitude: z.coerce.number().min(-90).max(90),

  longitude: z.coerce.number().min(-180).max(180),

  elevation: z.coerce.number().optional().nullable(),

  // An empty field means "unknown": keep it null instead of coercing it to 0.
  refreshMinutes: z.preprocess(
    (value) => (value === "" ? null : value),
    z.coerce
      .number()
      .int("webcamCreation.errorMessage.refreshMinutesPositive")
      .positive("webcamCreation.errorMessage.refreshMinutesPositive")
      .nullable()
      .optional(),
  ),
});

export type CreateWebcamInputs = z.infer<typeof createWebcamSchema>;
