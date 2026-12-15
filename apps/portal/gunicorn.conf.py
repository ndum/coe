"""Settings of gunicorn for the portal, gunicorn reads this file from its working folder"""
import os

wsgi_app = "portal:create_app()"
bind = f"0.0.0.0:{os.environ.get('PORT', '8080')}"
# One process per CPU, so a load test can keep every CPU of the instance busy. The threads keep a
# process answering while one of its requests waits for the database or S3
workers = os.cpu_count() or 2
threads = 4
# gunicorn builds the portal once and then starts the processes, so the tables are created only once
preload_app = True
# The load balancer keeps an idle connection to a server open for 60 seconds. If gunicorn closes it
# first, a request that the load balancer sends at that moment ends in a 502, so gunicorn waits longer
keepalive = 75
accesslog = "-"
# The control socket of gunicorn lives in the home folder, which the user of the portal cannot
# write, and the portal does not need it
control_socket_disable = True
# Behind a load balancer the first field shows the client from X-Forwarded-For, the last one the
# time of the request in milliseconds
access_log_format = '%({x-forwarded-for}i)s %(h)s "%(r)s" %(s)s %(b)s %(M)sms'
