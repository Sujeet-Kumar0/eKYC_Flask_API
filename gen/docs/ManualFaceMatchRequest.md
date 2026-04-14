# ManualFaceMatchRequest


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**source_image** | **str** | Source image - Base64 or URL | 
**target_image** | **str** | Target image - Base64 or URL | 
**threshold** | **float** | Match threshold (0-1) | [optional] [default to 0.6]

## Example

```python
from openapi_client.models.manual_face_match_request import ManualFaceMatchRequest

# TODO update the JSON string below
json = "{}"
# create an instance of ManualFaceMatchRequest from a JSON string
manual_face_match_request_instance = ManualFaceMatchRequest.from_json(json)
# print the JSON string representation of the object
print(ManualFaceMatchRequest.to_json())

# convert the object into a dict
manual_face_match_request_dict = manual_face_match_request_instance.to_dict()
# create an instance of ManualFaceMatchRequest from a dict
manual_face_match_request_from_dict = ManualFaceMatchRequest.from_dict(manual_face_match_request_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


