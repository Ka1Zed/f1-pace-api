from locust import HttpUser, between, task


class PaceUser(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(1)
    def health(self):
        self.client.get("/health")

    @task(4)
    def pace(self):
        with self.client.post(
            "/pace",
            json={"lap_times_seconds": [90, 85, 100, 87]},
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure("Expected HTTP 200")
                return

            expected = {
                "best_lap_seconds": 85.0,
                "median_lap_seconds": 88.5,
                "lap_count": 4,
            }

            try:
                if response.json() != expected:
                    response.failure("Incorrect pace calculation")
            except ValueError:
                response.failure("Invalid JSON response")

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
