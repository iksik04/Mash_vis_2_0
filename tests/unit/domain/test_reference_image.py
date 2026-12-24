import pytest

from mas_vis.domain.reference_image import ProcessingStatus, ReferenceImage


@pytest.fixture
def reference_image() -> ReferenceImage:
    return ReferenceImage(
        width=640,
        height=480,
        channels=3,
        dtype="uint8",
        image_checksum="source-checksum",
        source_image_path="reference/source_image.npy",
        bin_threshold=127,
        min_ext_contour_len=100,
    )


def test_create_reference_image(reference_image: ReferenceImage) -> None:
    assert reference_image.width == 640
    assert reference_image.height == 480
    assert reference_image.channels == 3
    assert reference_image.dtype == "uint8"
    assert reference_image.image_checksum == "source-checksum"
    assert reference_image.source_image_path == "reference/source_image.npy"
    assert reference_image.bin_threshold == 127
    assert reference_image.min_ext_contour_len == 100
    assert reference_image.processing_status == ProcessingStatus.NOT_PROCESSED
    assert reference_image.is_valid is False


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("width", 0),
        ("height", -1),
        ("channels", 1),
        ("dtype", "float32"),
        ("image_checksum", ""),
        ("source_image_path", ""),
        ("source_image_path", "../source.npy"),
        ("source_image_path", "/absolute/source.npy"),
        ("source_image_path", "C:\\source.npy"),
        ("bin_threshold", -1),
        ("bin_threshold", 256),
        ("min_ext_contour_len", 0),
    ],
)
def test_create_reference_image_rejects_invalid_values(
    field: str,
    value: object,
) -> None:
    arguments = {
        "width": 640,
        "height": 480,
        "channels": 3,
        "dtype": "uint8",
        "image_checksum": "checksum",
        "source_image_path": "source.npy",
        "bin_threshold": 127,
        "min_ext_contour_len": 100,
    }
    arguments[field] = value

    with pytest.raises(ValueError):
        ReferenceImage(**arguments)


def test_update_source_resets_processing_results(
    reference_image: ReferenceImage,
) -> None:
    reference_image.set_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        binary_image_path="results/binary.npy",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="contour-checksum",
        contour_path="results/contour.npy",
        center=(320.0, 240.0),
    )

    reference_image.update_source(
        width=800,
        height=600,
        channels=3,
        dtype="uint8",
        image_checksum="new-checksum",
        source_image_path="reference/new_source.npy",
    )

    assert reference_image.width == 800
    assert reference_image.height == 600
    assert reference_image.image_checksum == "new-checksum"
    assert reference_image.processing_status == ProcessingStatus.NOT_PROCESSED
    assert reference_image.is_valid is False
    assert reference_image.binary_image_path is None
    assert reference_image.contour_path is None
    assert reference_image.center is None


def test_update_processing_parameters_resets_results(
    reference_image: ReferenceImage,
) -> None:
    reference_image.set_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        binary_image_path="results/binary.npy",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="contour-checksum",
        contour_path="results/contour.npy",
        center=(320.0, 240.0),
    )

    reference_image.update_processing_parameters(bin_threshold=150)

    assert reference_image.bin_threshold == 150
    assert reference_image.processing_status == ProcessingStatus.NOT_PROCESSED
    assert reference_image.is_valid is False
    assert reference_image.center is None


def test_update_processing_parameters_with_same_values_keeps_results(
    reference_image: ReferenceImage,
) -> None:
    reference_image.set_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        binary_image_path="results/binary.npy",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="contour-checksum",
        contour_path="results/contour.npy",
        center=(320.0, 240.0),
    )

    reference_image.update_processing_parameters(
        bin_threshold=127,
        min_ext_contour_len=100,
    )

    assert reference_image.processing_status == ProcessingStatus.SUCCEEDED
    assert reference_image.is_valid is True


def test_set_successful_processing_results(
    reference_image: ReferenceImage,
) -> None:
    reference_image.set_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        binary_image_path="results/binary.npy",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="contour-checksum",
        contour_path="results/contour.npy",
        center=(320.0, 240.0),
    )

    assert reference_image.processing_status == ProcessingStatus.SUCCEEDED
    assert reference_image.is_valid is True
    assert reference_image.binary_image_shape == (480, 640)
    assert reference_image.contour_shape == (100, 2)
    assert reference_image.center == (320.0, 240.0)


def test_set_failed_processing_results_with_binary_image(
    reference_image: ReferenceImage,
) -> None:
    reference_image.set_processing_results(
        processing_status=ProcessingStatus.FAILED,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        binary_image_path="results/binary.npy",
    )

    assert reference_image.processing_status == ProcessingStatus.FAILED
    assert reference_image.is_valid is False
    assert reference_image.binary_image_path == "results/binary.npy"
    assert reference_image.contour_path is None
    assert reference_image.center is None


def test_set_failed_processing_results_without_results(
    reference_image: ReferenceImage,
) -> None:
    reference_image.set_processing_results(
        processing_status=ProcessingStatus.FAILED,
    )

    assert reference_image.processing_status == ProcessingStatus.FAILED
    assert reference_image.is_valid is False


@pytest.mark.parametrize(
    "kwargs",
    [
        {
            "processing_status": ProcessingStatus.SUCCEEDED,
        },
        {
            "processing_status": ProcessingStatus.SUCCEEDED,
            "binary_image_shape": (480, 640),
            "binary_image_dtype": "uint8",
            "binary_image_path": "binary.npy",
        },
        {
            "processing_status": ProcessingStatus.FAILED,
            "contour_shape": (100, 2),
            "contour_dtype": "int32",
            "contour_checksum": "checksum",
            "contour_path": "contour.npy",
        },
        {
            "processing_status": ProcessingStatus.FAILED,
            "center": (320.0, 240.0),
        },
        {
            "processing_status": ProcessingStatus.NOT_PROCESSED,
        },
    ],
)
def test_set_processing_results_rejects_inconsistent_results(
    reference_image: ReferenceImage,
    kwargs: dict[str, object],
) -> None:
    with pytest.raises(ValueError):
        reference_image.set_processing_results(**kwargs)


def test_clear_processing_results(
    reference_image: ReferenceImage,
) -> None:
    reference_image.set_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        binary_image_path="results/binary.npy",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="contour-checksum",
        contour_path="results/contour.npy",
        center=(320.0, 240.0),
    )

    reference_image.clear_processing_results()

    assert reference_image.processing_status == ProcessingStatus.NOT_PROCESSED
    assert reference_image.is_valid is False
    assert reference_image.binary_image_shape is None
    assert reference_image.contour_shape is None
    assert reference_image.center is None


def test_compare_processing_results_returns_true(
    reference_image: ReferenceImage,
) -> None:
    reference_image.set_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        binary_image_path="results/binary.npy",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="contour-checksum",
        contour_path="results/contour.npy",
        center=(320.0, 240.0),
    )

    result = reference_image.compare_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        center_tolerance=0.01,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="contour-checksum",
        center=(320.005, 240.005),
    )

    assert result is True


def test_compare_processing_results_returns_false_for_different_checksum(
    reference_image: ReferenceImage,
) -> None:
    reference_image.set_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        binary_image_path="results/binary.npy",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="original-checksum",
        contour_path="results/contour.npy",
        center=(320.0, 240.0),
    )

    result = reference_image.compare_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        center_tolerance=0.01,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="different-checksum",
        center=(320.0, 240.0),
    )

    assert result is False


def test_compare_processing_results_does_not_modify_model(
    reference_image: ReferenceImage,
) -> None:
    reference_image.set_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        binary_image_path="results/binary.npy",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="contour-checksum",
        contour_path="results/contour.npy",
        center=(320.0, 240.0),
    )

    reference_image.compare_processing_results(
        processing_status=ProcessingStatus.SUCCEEDED,
        center_tolerance=0.01,
        binary_image_shape=(480, 640),
        binary_image_dtype="uint8",
        contour_shape=(100, 2),
        contour_dtype="int32",
        contour_checksum="different-checksum",
        center=(320.0, 240.0),
    )

    assert reference_image.is_valid is True
    assert reference_image.contour_checksum == "contour-checksum"
    assert reference_image.center == (320.0, 240.0)


def test_compare_processing_results_rejects_negative_tolerance(
    reference_image: ReferenceImage,
) -> None:
    with pytest.raises(ValueError):
        reference_image.compare_processing_results(
            processing_status=ProcessingStatus.NOT_PROCESSED,
            center_tolerance=-0.1,
        )