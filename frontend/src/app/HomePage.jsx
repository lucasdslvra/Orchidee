import { Badge, Container, Stack, Text, Title } from "@mantine/core";

import { useHealth } from "../api/queries/useHealth";

/** Provisional home page: proves that the front end reaches the API. */
export default function HomePage() {
  const { data, isPending, isError } = useHealth();

  let status;
  if (isPending) {
    status = <Text c="dimmed">Vérification de l’API…</Text>;
  } else if (isError || data?.status !== "ok") {
    status = (
      <Badge color="red" size="lg">
        API injoignable
      </Badge>
    );
  } else {
    status = (
      <Badge color="green" size="lg">
        API OK
      </Badge>
    );
  }

  return (
    <Container size="sm" py="xl">
      <Stack align="flex-start">
        <Title order={1}>L’Orchidée</Title>
        <Text>Application en cours de construction.</Text>
        <div role="status" aria-live="polite">
          {status}
        </div>
      </Stack>
    </Container>
  );
}
