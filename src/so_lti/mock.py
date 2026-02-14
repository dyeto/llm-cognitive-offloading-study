llm_out_example = """
{
    "TA": {
        "value": 1,
        "evidence": "synchronize the states between multiple threads; Each bot is a thread that keeps the state of blocked and not-blocked cells; How to achieve that?"
    },
    "PL": {
        "value": 1,
        "evidence": "As far as I understand I should prevent search until the state of cellState is updated in receiveNotification message or prevent updating cellState if search started."
    },
    "EN": {
        "value": 0,
        "evidence": ""
    },
    "MO": {
        "value": 0,
        "evidence": ""
    },
    "EV": {
        "value": 0,
        "evidence": ""
    },
    "SC": {
        "value": 1,
        "evidence": "I also don't exclude that the table itself is responsible for that overlapping - as it is subscribed to thread events too; @zapl how to achieve that? I mean to notify back that it should recalculate the path?"
    },
    "HR": {
        "value": 1,
        "evidence": "Responds to clarifications: @zapl so you suggest to use single table and provide synchronized access to that?; @Thomas player will act separately."
    },
    "RF": {
        "value": 0,
        "evidence": ""
    }
}

"""
