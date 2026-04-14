# FaceMatchRequest


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**image1** | **str** | First image (source/Aadhaar) - Base64 or URL | 
**image2** | **str** | Second image (target/selfie) - Base64 or URL | 

## Example

```python
from openapi_models.models.face_match_request import FaceMatchRequest

# TODO update the JSON string below
json = "{}"
# create an instance of FaceMatchRequest from a JSON string
face_match_request_instance = FaceMatchRequest.from_json(json)
# print the JSON string representation of the object
print(FaceMatchRequest.to_json())

# convert the object into a dict
face_match_request_dict = face_match_request_instance.to_dict()
# create an instance of FaceMatchRequest from a dict
face_match_request_from_dict = FaceMatchRequest.from_dict(face_match_request_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


