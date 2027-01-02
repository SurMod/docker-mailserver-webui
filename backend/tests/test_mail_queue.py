import pytest

from app.services import mail_queue
from app.services.stack_integrations import StackIntegrationService

QUEUE = """-Queue ID-  --Size--  ----Arrival Time---- -Sender/Recipient-------
4FDF2285181     1234 Fri Jan  1 11:20:40  sender@example.com
   (connect to mx.example.net[192.0.2.1]:25: Connection timed out)
                                         someone@example.net

4g2Xy31zWzz9Hb*     567 Sat Jan 12 01:02:03  MAILER-DAEMON
                                         other@example.net

-- 2 Kbytes in 2 Requests.
"""


def test_dashboard_and_queue_page_agree(internal):
    internal("v18.1.3").programs["mailq"] = (0, QUEUE, "")
    queue = mail_queue.get_queue()
    assert [(e["queue_id"], e["size"], e["sender"], e["active"]) for e in queue["entries"]] == [
        ("4FDF2285181", 1234, "sender@example.com", False), ("4g2Xy31zWzz9Hb", 567, "MAILER-DAEMON", True)]
    assert StackIntegrationService().get_mailq() == queue


def test_empty_queue(internal):
    internal("v18.1.3").programs["mailq"] = (0, "Mail queue is empty\n", "")
    assert StackIntegrationService().get_mailq()["count"] == 0


@pytest.mark.parametrize("action", [mail_queue.delete_message, mail_queue.hold_message, mail_queue.release_message])
def test_only_single_messages(internal, action):
    docker = internal("v18.1.3")
    docker.programs["postsuper"] = (0, "", "")
    for bad in ("ALL", "all", "", "-d", "AB;C", "ABC\n"):
        action(bad)
    assert docker.executed() == []
    assert action("4g2Xy31zWzz9Hb")["ok"]
