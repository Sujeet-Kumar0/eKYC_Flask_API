# FaceMatchResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**status** | **int** |  | [optional] 
**message** | **str** |  | [optional] 
**data** | [**FaceMatchData**](FaceMatchData.md) |  | [optional] 

## Example

```python
from openapi_client.models.face_match_response import FaceMatchResponse

# TODO update the JSON string below
json = "{}"
# create an instance of FaceMatchResponse from a JSON string
face_match_response_instance = FaceMatchResponse.from_json(json)
# print the JSON string representation of the object
print(FaceMatchResponse.to_json())

# convert the object into a dict
face_match_response_dict = face_match_response_instance.to_dict()
# create an instance of FaceMatchResponse from a dict
face_match_response_from_dict = FaceMatchResponse.from_dict(face_match_response_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


