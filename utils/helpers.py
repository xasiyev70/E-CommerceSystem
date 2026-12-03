import uuid

from datetime import datetime


def unikalId(): 
    unikalId = uuid.uuid4().hex[:8] 
    return unikalId
 
def createdAt():
    createDate = datetime.now().isoformat()
    return createDate


