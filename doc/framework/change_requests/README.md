# Frozen Interface Change Requests

One YAML file represents one proposed change to one frozen path. A request must contain exact baseline and proposed SHA-256 values, an engineering rationale, affected missions, approval status, and evidence for the cross-family matrix, quick regression, encoding gate, and release checksums.

An approved request does not modify the immutable baseline automatically. Frozen drift remains release-blocking until the requested change is reviewed, all evidence passes, the release version is advanced, and a new baseline is deliberately established.
