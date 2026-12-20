import unittest

from aiops.app.dependencies import get_downstream_impact, get_upstream_dependencies


class TestDependencies(unittest.TestCase):
    def test_mongodb_downstream_impact(self):
        impacted = get_downstream_impact("mongodb")
        for svc in ["catalogue", "user", "cart", "shipping", "payment", "frontend"]:
            self.assertIn(svc, impacted)

    def test_frontend_upstream_dependencies(self):
        upstream = get_upstream_dependencies("frontend")
        for svc in ["mongodb", "redis", "mysql", "rabbitmq", "catalogue", "user", "cart", "shipping", "payment"]:
            self.assertIn(svc, upstream)


if __name__ == "__main__":
    unittest.main()
