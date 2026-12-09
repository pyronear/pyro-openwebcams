export type WebcamFormState = {
  success?: boolean;
  createWebcamForm?: FormData;
  errors?: Record<string, string[]>;
  formError?: string;
};
