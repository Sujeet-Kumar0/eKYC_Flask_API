# AadhaarBackResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**status** | **int** |  | [optional] 
**message** | **str** |  | [optional] 
**data** | [**AadhaarBackData**](AadhaarBackData.md) |  | [optional] 

## Example

```python
from openapi_client.models.aadhaar_back_response import AadhaarBackResponse

# TODO update the JSON string below
json = "{}"
# create an instance of AadhaarBackResponse from a JSON string
aadhaar_back_response_instance = AadhaarBackResponse.from_json(json)
# print the JSON string representation of the object
print(AadhaarBackResponse.to_json())

# convert the object into a dict
aadhaar_back_response_dict = aadhaar_back_response_instance.to_dict()
# create an instance of AadhaarBackResponse from a dict
aadhaar_back_response_from_dict = AadhaarBackResponse.from_dict(aadhaar_back_response_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


