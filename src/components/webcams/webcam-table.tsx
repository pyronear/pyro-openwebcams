import { useTranslations } from "next-intl";

import {
  Link,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";

import { ScrappingTrigger } from "@/components/webcams/scrapping-trigger";

import { WebcamWithStatus } from "@/types/webcam-types";

type WebcamTableProps = {
  webcams: WebcamWithStatus[];
};

export const WebcamTable = ({ webcams }: WebcamTableProps) => {
  const t = useTranslations("webcams");
  const t_db = useTranslations("db");

  return (
    <div style={{ padding: "24px" }}>
      <Stack
        alignItems={{ md: "flex-start", xs: "stretch" }}
        direction={{ md: "row", xs: "column" }}
        justifyContent="space-between"
        spacing={2}
        sx={{ mb: 3 }}
      >
        <Typography variant="h1">{t("webcamList.title")}</Typography>

        <ScrappingTrigger align="flex-end" />
      </Stack>

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>{t("webcamList.tableHeader.name")}</TableCell>

              <TableCell>{t("webcamList.tableHeader.angleOfView")}</TableCell>

              <TableCell>{t("webcamList.tableHeader.latitude")}</TableCell>

              <TableCell>{t("webcamList.tableHeader.longitude")}</TableCell>

              <TableCell>{t("webcamList.tableHeader.elevation")}</TableCell>

              <TableCell>
                {t("webcamList.tableHeader.refreshMinutes")}
              </TableCell>

              <TableCell>{t("webcamList.tableHeader.mediaType")}</TableCell>

              <TableCell>
                {t("webcamList.tableHeader.activityStatus")}
              </TableCell>

              <TableCell>
                {t("webcamList.tableHeader.integrationStatus")}
              </TableCell>
            </TableRow>
          </TableHead>

          <TableBody>
            {webcams.map((webcam) => (
              <TableRow key={webcam.id}>
                <TableCell>
                  {webcam.url ? (
                    <Link href={webcam.url}>{webcam.name}</Link>
                  ) : (
                    webcam.name
                  )}
                </TableCell>

                <TableCell>{webcam.angleOfView}</TableCell>

                <TableCell>{webcam.latitude}</TableCell>

                <TableCell>{webcam.longitude}</TableCell>

                <TableCell>{webcam.elevation ?? "—"}</TableCell>

                <TableCell>{webcam.refreshMinutes ?? "—"}</TableCell>

                <TableCell>
                  {webcam.mediaType
                    ? t(`webcamList.mediaType.${webcam.mediaType}`)
                    : "—"}
                </TableCell>

                <TableCell>
                  {webcam.activityStatus
                    ? t(`webcamList.activityStatus.${webcam.activityStatus}`)
                    : "—"}
                </TableCell>

                <TableCell>{t_db(webcam.integrationStatus.labelKey)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
    </div>
  );
};
