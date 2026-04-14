# AadhaarMaskingResponseData


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**masked_image** | **str** | Base64 encoded masked image | [optional] 

## Example

```python
from openapi_client.models.aadhaar_masking_response_data import AadhaarMaskingResponseData

# TODO update the JSON string below
json = "{}"
# create an instance of AadhaarMaskingResponseData from a JSON string
aadhaar_masking_response_data_instance = AadhaarMaskingResponseData.from_json(json)
# print the JSON string representation of the object
print(AadhaarMaskingResponseData.to_json())

# convert the object into a dict
aadhaar_masking_response_data_dict = aadhaar_masking_response_data_instance.to_dict()
# create an instance of AadhaarMaskingResponseData from a dict
aadhaar_masking_response_data_from_dict = AadhaarMaskingResponseData.from_dict(aadhaar_masking_response_data_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


