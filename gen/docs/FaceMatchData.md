# FaceMatchData


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**is_match** | **bool** |  | [optional] 
**confidence** | **float** |  | [optional] 
**threshold** | **float** |  | [optional] 

## Example

```python
from openapi_client.models.face_match_data import FaceMatchData

# TODO update the JSON string below
json = "{}"
# create an instance of FaceMatchData from a JSON string
face_match_data_instance = FaceMatchData.from_json(json)
# print the JSON string representation of the object
print(FaceMatchData.to_json())

# convert the object into a dict
face_match_data_dict = face_match_data_instance.to_dict()
# create an instance of FaceMatchData from a dict
face_match_data_from_dict = FaceMatchData.from_dict(face_match_data_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


