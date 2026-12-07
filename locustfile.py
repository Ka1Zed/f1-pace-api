from locust import HttpUser, between, task


class PaceUser(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(1)
    def health(self):
        self.client.get("/health")

    @task(4)
    def pace(self):
        self.client.post(
            "/pace",
            json={"lap_times_seconds": [90, 85, 100, 87]},
        )

    @task(1)
    def invalid_pace(self):
        with self.client.post(
            "/pace",
            json={"lap_times_seconds": [-90, 85]},
            name="/pace (invalid)",
            catch_response=True,
        ) as response:
            if response.status_code == 422:
                response.success()
            else:
                response.failure("Expected HTTP 422")
