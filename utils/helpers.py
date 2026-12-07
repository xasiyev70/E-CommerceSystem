import uuid

from datetime import datetime


def unikalID(): 
    unikalId = uuid.uuid4().hex[:8] 
    return unikalId
 
def createAt():
    createDate = datetime.now().isoformat()
    return createDate


