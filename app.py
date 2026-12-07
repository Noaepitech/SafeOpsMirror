import os

from config import vuln_app

'''
 Decide if you want to server a vulnerable version or not!
 DO NOTE: some functionalities will still be vulnerable even if the value is set to 0
          as it is a matter of bad practice. Such an example is the debug endpoint.
'''
vuln = int(os.getenv('vulnerable', '1'))
# vuln=1
# token alive for how many seconds?
alive = int(os.getenv('tokentimetolive', '60'))


# start the app on port 5000; host and debug come from the environment (local only by default)
if __name__ == '__main__':
    vuln_app.run(host=os.getenv('VAMPI_HOST', '127.0.0.1'), port=5000, debug=os.getenv('VAMPI_DEBUG', '0') == '1')
