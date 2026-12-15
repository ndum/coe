"""Settings of gunicorn for the API of the receipts, gunicorn reads this file from its working folder"""
import os

wsgi_app = "receipts:create_app()"
bind = f"0.0.0.0:{os.environ.get('PORT', '8080')}"
# One process per CPU, and threads, so a process keeps answering while an upload goes to S3
workers = os.cpu_count() or 2
threads = 4
preload_app = True
# The load balancer keeps an idle connection to a task open for 60 seconds. If gunicorn closes it
# first, a request that the load balancer sends at that moment ends in a 502, so gunicorn waits longer
keepalive = 75
accesslog = "-"
# The control socket of gunicorn lives in the home folder, which the user of the API cannot write,
# and the API does not need it
control_socket_disable = True
# The log shows the path without the query, because the first visit of a mandate carries its token
# there. The first field shows the client from X-Forwarded-For, the last one the time in milliseconds
access_log_format = '%({x-forwarded-for}i)s %(h)s "%(m)s %(U)s" %(s)s %(b)s %(M)sms'
