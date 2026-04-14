# AadhaarMaskingResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**status** | **int** |  | [optional] 
**message** | **str** |  | [optional] 
**data** | [**AadhaarMaskingResponseData**](AadhaarMaskingResponseData.md) |  | [optional] 

## Example

```python
from openapi_models.models.aadhaar_masking_response import AadhaarMaskingResponse

# TODO update the JSON string below
json = "{}"
# create an instance of AadhaarMaskingResponse from a JSON string
aadhaar_masking_response_instance = AadhaarMaskingResponse.from_json(json)
# print the JSON string representation of the object
print(AadhaarMaskingResponse.to_json())

# convert the object into a dict
aadhaar_masking_response_dict = aadhaar_masking_response_instance.to_dict()
# create an instance of AadhaarMaskingResponse from a dict
aadhaar_masking_response_from_dict = AadhaarMaskingResponse.from_dict(aadhaar_masking_response_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


