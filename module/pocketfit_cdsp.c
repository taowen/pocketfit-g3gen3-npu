// SPDX-License-Identifier: GPL-2.0-only
#include <linux/dma-mapping.h>
#include <linux/module.h>
#include <linux/of_address.h>
#include <linux/of_platform.h>

static struct platform_device *cdsp;

static int __init pocketfit_cdsp_init(void)
{
	struct device_node *node;
	struct platform_device *parent, *existing;
	struct platform_device_info info = {};
	struct resource resource;
	u32 soc[2], board[2];
	const char *status;
	int ret;

	if (!of_device_is_compatible(of_root, "qcom,pineapplep-qrd") ||
	    of_property_read_u32_array(of_root, "qcom,msm-id", soc, 2) ||
	    soc[0] != 682 || soc[1] != 0x20000 ||
	    of_property_read_u32_array(of_root, "qcom,board-id", board, 2) ||
	    board[0] != 0x1000b || board[1] != 0)
		return -ENODEV;

	node = of_find_node_by_path("/soc/remoteproc-cdsp@32300000");
	if (!node)
		return -ENODEV;

	ret = -ENODEV;
	if (!of_device_is_compatible(node, "qcom,pineapple-cdsp-pas") ||
	    of_property_read_string(node, "status", &status) ||
	    strcmp(status, "no"))
		goto out_node;

	existing = of_find_device_by_node(node);
	if (existing) {
		put_device(&existing->dev);
		ret = -EEXIST;
		goto out_node;
	}

	ret = of_address_to_resource(node, 0, &resource);
	if (ret)
		goto out_node;
	if (resource.start != 0x32300000 || resource_size(&resource) != SZ_64K) {
		ret = -EINVAL;
		goto out_node;
	}

	parent = of_find_device_by_node(node->parent);
	if (!parent) {
		ret = -ENODEV;
		goto out_node;
	}
	/* The stock PAS driver resolves IRQs and suppliers through this fwnode. */
	info.parent = &parent->dev;
	info.fwnode = of_fwnode_handle(node);
	info.name = "32300000.remoteproc-cdsp";
	info.id = PLATFORM_DEVID_NONE;
	info.res = &resource;
	info.num_res = 1;
	info.dma_mask = DMA_BIT_MASK(32);
	cdsp = platform_device_register_full(&info);
	ret = PTR_ERR_OR_ZERO(cdsp);
	put_device(&parent->dev);
out_node:
	of_node_put(node);
	return ret;
}

static void __exit pocketfit_cdsp_exit(void)
{
	platform_device_unregister(cdsp);
}

module_init(pocketfit_cdsp_init);
module_exit(pocketfit_cdsp_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Register the Pocket FIT SG8350P compute DSP with the stock PAS driver");
